"""Round 8: ask-only routable share on the frozen split. Usage: route_ask.py <work_dir> <out.json>. See notes/r8_prereg.md"""
import json, sys
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

work = Path(sys.argv[1]); out = sys.argv[2]
T = {}
for l in open(work / "turns.jsonl"):
    d = json.loads(l); T[d["key"]] = d
lab = json.load(open(work / "labels.json")); cutoff = json.load(open(work / "harness.json"))["cutoff"]
z = np.load(work / "emb.npz"); keys = z["keys"]
y = np.array([lab[k] for k in keys]); st = np.array([T[k]["started"] for k in keys])
ag = np.array([T[k]["agent"] for k in keys]); sid = np.array([T[k]["sid"] for k in keys])
w = np.array([len(T[k]["reply"]) for k in keys], float)
alen = np.log1p([len(T[k]["ask"]) for k in keys])
agents = sorted(set(ag))
X = np.hstack([z["ask"], alen[:, None], np.stack([(ag == a).astype(float) for a in agents], 1)])
test = st >= cutoff
tr = np.where(~test)[0]; tr = tr[np.argsort(st[tr])]
cut = int(len(tr) * .75); fit, cal, te = tr[:cut], tr[cut:], np.where(test)[0]
C = y[tr].mean()
m = LogisticRegression(C=0.5, max_iter=2000).fit(X[fit], y[fit])
pc, pt = m.predict_proba(X[cal])[:, 1], m.predict_proba(X[te])[:, 1]
print(f"n={len(y)} fit={len(fit)} cal={len(cal)} test={len(te)} C={C:.3f} test_base={y[te].mean():.3f} "
      f"cal AUC={roc_auc_score(y[cal], pc):.3f} test AUC={roc_auc_score(y[te], pt):.3f}")
o = np.argsort(pc); cs = np.cumsum(y[cal][o]) / np.arange(1, len(o) + 1)
ok = np.where(cs <= C)[0]; ok = ok[ok >= 19]
k = int(ok.max() + 1) if len(ok) else 0
thr = pc[o][k - 1] if k else -1.0
print(f"cal routable share {k / len(cal):.3f}, cal corr {cs[k - 1] if k else float('nan'):.3f}, thr {thr:.4f}")
R = pt <= thr
Rl = np.zeros(len(te), bool); Rl[np.argsort(alen[te])[:R.sum()]] = True
rng = np.random.default_rng(0)

def stats(msk):
    return dict(share=float(msk.mean()), tshare=float(w[te][msk].sum() / w[te].sum()),
                corr=float(y[te][msk].mean()) if msk.sum() else float("nan"))

S, SL = stats(R), stats(Rl)
print("variant", S, "\nlen-only", SL, "\ntest base", y[te].mean())
us = np.unique(sid[te]); idxs = {s: np.where(sid[te] == s)[0] for s in us}
bs = []
for _ in range(2000):
    ii = np.concatenate([idxs[s] for s in rng.choice(us, len(us))])
    r = R[ii]; yy = y[te][ii]; ww = w[te][ii]
    if r.sum() == 0:
        continue
    bs.append((ww[r].sum() / ww.sum(), yy[r].mean(), yy[r].mean() - yy.mean(), r.mean()))
bs = np.array(bs)
ci = lambda a: [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
res = dict(C=float(C), n_test=len(te), thr=float(thr), variant=S, lenonly=SL, test_base=float(y[te].mean()),
           ci_tshare=ci(bs[:, 0]), ci_corr=ci(bs[:, 1]), ci_diff_vs_base=ci(bs[:, 2]), ci_share=ci(bs[:, 3]),
           test_auc=float(roc_auc_score(y[te], pt)), cal_share=k / len(cal),
           by_agent={a: dict(n=int((ag[te] == a).sum()), routable=int(R[ag[te] == a].sum())) for a in agents})

# ---- post-review checks (added after the first run, on advisor review; post hoc) ----
ytest, wtest = y[te], w[te]
pl = []
for _ in range(200):  # placebo: random subset of the same size rule, k from permuted-score cal threshold
    o2 = np.argsort(rng.permutation(pc)); cs2 = np.cumsum(y[cal][o2]) / np.arange(1, len(o2) + 1)
    ok2 = np.where(cs2 <= C)[0]; ok2 = ok2[ok2 >= 19]
    k2 = int(ok2.max() + 1) if len(ok2) else 0
    rr = np.zeros(len(te), bool); rr[rng.permutation(len(te))[: int(round(k2 / len(cal) * len(te)))]] = True
    pl.append(wtest[rr].sum() / wtest.sum())
pl = np.array(pl)
res["placebo_tshare"] = dict(mean=float(pl.mean()), p5=float(np.percentile(pl, 5)), p95=float(np.percentile(pl, 95)))
d = []
for _ in range(2000):
    ii = np.concatenate([idxs[s] for s in rng.choice(us, len(us))])
    d.append(ytest[ii][R[ii]].mean() - ytest[ii][Rl[ii]].mean())
res["ci_variant_minus_lenonly_corr"] = ci(np.array(d)); res["point_variant_minus_lenonly"] = S["corr"] - SL["corr"]
rl = np.array([len(T[k]["reply"]) for k in keys])
res["reply_len"] = dict(max=int(rl.max()), p50=float(np.median(rl)), p99=float(np.percentile(rl, 99)))
nt = np.array([len(T[k]["tools"]) for k in keys], float)[te]
res["toolcount_share_post_hoc"] = float(nt[R].sum() / max(nt.sum(), 1))
res["flagged"] = dict(n=int((~R).sum()), corr=float(ytest[~R].mean()), routable_corr=float(ytest[R].mean()))
oo = np.argsort(pt); ol = np.argsort(alen[te])
res["safest_curve_post_hoc"] = {str(f): float(ytest[oo[: int(f * len(te))]].mean()) for f in (0.05, 0.1, 0.2, 0.3, 0.5)}
res["safest_curve_lenonly_post_hoc"] = {str(f): float(ytest[ol[: int(f * len(te))]].mean()) for f in (0.05, 0.1, 0.2, 0.3, 0.5)}
print(json.dumps(res, indent=1)); json.dump(res, open(out, "w"), indent=1)
