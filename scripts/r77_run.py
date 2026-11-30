import sys, collections, json
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts")
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r73_run.py").read().split("\n")
exec("\n".join(src[:62]))  # frozen r61 fit; cut = train-fit LR 0.90 quantile on te (r76 convention)
from r77_head import head
oof = np.load(W / "r77_oof.npy")
assert len(oof) == len(tr)
ocut = np.quantile(oof, 0.90)
ofire = oof >= ocut
th = [head(r) for r in tr]
d = collections.defaultdict(lambda: [0, 0])
for i in range(len(tr)):
    if ofire[i]:
        d[th[i]][0] += 1
        d[th[i]][1] += int(ytr[i])
suppress = sorted(h for h, (f, p) in d.items() if f >= 100 and p / f < 0.15)
S = set(suppress)
yte = np.array([r["cls"] is not None for r in te])
fire = pte >= cut
keepm = np.array([head(r) not in S for r in te])
fire2 = fire & keepm
f = first(te)
term_false = int(sum(1 for i, r in enumerate(te) if fire[i] and r["tool"] == "terminal" and r["cls"] is None))
res = dict(suppress=suppress, ocut=float(ocut), te_cut=float(cut), repro_term_false_fires=term_false,
           fires_before=int(fire.sum()), fires_after=int(fire2.sum()), reduction=float(1 - fire2.sum() / fire.sum()),
           first_pos=int(f.sum()), recall_before=float(fire[f].mean()), recall_after=float(fire2[f].mean()),
           precision_before=float((fire & yte).sum() / fire.sum()), precision_after=float((fire2 & yte).sum() / fire2.sum()))
res["recall_loss"] = res["recall_before"] - res["recall_after"]
res["verdict"] = "KEEP" if res["reduction"] >= 0.25 and res["recall_loss"] <= 0.05 else "DROP"
# per-class recall loss
cl = collections.defaultdict(lambda: [0, 0, 0])
for i, r in enumerate(te):
    if f[i]:
        c = cl[r["cls"]]
        c[0] += 1
        c[1] += int(fire[i])
        c[2] += int(fire2[i])
res["by_class"] = {k: v for k, v in cl.items()}
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r77_out.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
