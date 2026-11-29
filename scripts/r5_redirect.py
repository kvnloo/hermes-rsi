"""Round 5: (a) validate a next-message redirect surrogate on judge labels (frozen split), (b) count eligible turns/events in
tek interactive sessions, (c) if >= 100 predicted events, compare redirect rate evidence-missing vs present (kind=run),
stratified by tool-count bucket x source, session-cluster bootstrap. usage: python -I r5_redirect.py <turns.jsonl> <work dir> <out.json>
Pre-registered: surrogate precision >= 0.70 on test at chosen threshold; >= 100 events; primary = tek, turns with a patch/write_file
call, clean end, has a next human message in same session (censored turns excluded; non-event variant is sensitivity)."""
import json, random, sys
from pathlib import Path
import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
turns_p, work, outp = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
EV = {"run": {"terminal", "execute_code", "process_manage"}, "lookup": {"read_file", "search_files", "session_search", "web_search", "web_extract", "terminal"}}
MUT = {"patch", "write_file"}


def ev(tools, kind):
    le = max((i for i, t in enumerate(tools) if t in MUT), default=-1)
    return any(t in EV[kind] for t in tools[le + 1:])


# ---- (a) surrogate
cut = json.loads((work / "harness.json").read_text())["cutoff"]
lab = json.loads((work / "labels.json").read_text())
rows = [json.loads(l) for l in open(work / "turns.jsonl")]
rows = [r for r in rows if r["key"] in lab and r.get("next")]
tr = [r for r in rows if r["started"] < cut]
te = [r for r in rows if r["started"] >= cut]
txt = lambda rs: [r["next"][:1500] for r in rs]
wv = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
cv = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=3, sublinear_tf=True, max_features=60000)
Xtr = hstack([wv.fit_transform(txt(tr)), cv.fit_transform(txt(tr))]).tocsr()
feat = lambda rs: hstack([wv.transform(txt(rs)), cv.transform(txt(rs))]).tocsr()
ytr = np.array([lab[r["key"]] for r in tr]); yte = np.array([lab[r["key"]] for r in te])
lr = LogisticRegression(C=3, max_iter=2000, class_weight="balanced").fit(Xtr, ytr)
pte = lr.predict_proba(feat(te))[:, 1]
from sklearn.metrics import roc_auc_score
sur = dict(n_train=len(tr), n_test=len(te), test_pos=int(yte.sum()), auc=round(float(roc_auc_score(yte, pte)), 3), thresholds={})
chosen = None
for th in (0.5, 0.6, 0.7, 0.8, 0.9):
    p = pte >= th
    prec = float(yte[p].mean()) if p.sum() else None
    rec = float(p[yte == 1].mean())
    sur["thresholds"][th] = dict(flagged=int(p.sum()), precision=prec and round(prec, 3), recall=round(rec, 3))
    if chosen is None and prec is not None and prec >= 0.70 and p.sum() >= 20:
        chosen = th
sur["chosen_threshold"] = chosen
# hermes-only slice of the test (closest to tek sessions)
hm = np.array([r["agent"] == "hermes" for r in te])
if chosen is not None and hm.sum():
    p = (pte >= chosen) & hm
    sur["hermes_test"] = dict(n=int(hm.sum()), pos=int(yte[hm].sum()), flagged=int(p.sum()), precision=round(float(yte[p].mean()), 3) if p.sum() else None)
print(json.dumps(sur, indent=1))
out = dict(surrogate=sur)

# ---- (b) turns
T = [json.loads(l) for l in open(turns_p)]
fun = dict(all=len(T))
T = [t for t in T if t["clean"]]; fun["clean"] = len(T)
T = [t for t in T if any(x in MUT for x in t["tools"])]; fun["with_mutation"] = len(T)
T = [t for t in T if t["end"] < t["tmax"] - 86400]; fun["not_last_24h"] = len(T)
fun["by_prof"] = {p: sum(1 for t in T if t["prof"] == p) for p in ("tek", "poteto")}
cens = [t for t in T if t["next"] is None]; fun["censored(no next human msg)"] = len(cens)
U = [t for t in T if t["next"] is not None and t["prof"] == "tek"]; fun["tek_with_next"] = len(U)
out["funnel"] = fun
if chosen is None:
    out["verdict_note"] = "surrogate failed precision floor"; Path(outp).write_text(json.dumps(out, indent=1)); print(json.dumps(fun)); sys.exit()
for t in U:
    t["red"] = int(lr.predict_proba(feat([dict(next=t["next"])]))[0, 1] >= chosen)
ne = sum(t["red"] for t in U)
out["events"] = ne; out["rate"] = round(ne / max(1, len(U)), 3)
print(json.dumps(fun), "events", ne)
if ne < 100:
    out["verdict_note"] = "below 100-event floor: INCONCLUSIVE by pre-registration; descriptive stats only"

random.seed(0)
bk = lambda n: "1-4" if n < 5 else "5-14" if n < 15 else "15-39" if n < 40 else "40+"
for t in U:
    t["bucket"] = bk(len(t["tools"]))


def strat(us, kd):
    num = den = 0
    for key in {(u["bucket"], u["src"]) for u in us}:
        s = [u for u in us if (u["bucket"], u["src"]) == key]
        a = [u["red"] for u in s if not ev(u["tools"], kd)]
        b = [u["red"] for u in s if ev(u["tools"], kd)]
        if a and b:
            w = len(a) * len(b) / (len(a) + len(b)); num += w * (sum(a) / len(a) - sum(b) / len(b)); den += w
    return num / den if den else None


sids = sorted({u["sid"] for u in U}); by = {}
for u in U:
    by.setdefault(u["sid"], []).append(u)
for kd in ("run", "lookup"):
    cell = {f"miss={a},red={b}": sum(1 for u in U if (not ev(u["tools"], kd)) == bool(a) and u["red"] == b) for a in (0, 1) for b in (0, 1)}
    bs = []
    for _ in range(1000):
        us = [u for s in (random.choice(sids) for _ in sids) for u in by[s]]
        v = strat(us, kd)
        if v is not None: bs.append(v)
    bs.sort()
    out[kd] = dict(cells=cell, miss_share=round(sum(1 for u in U if not ev(u["tools"], kd)) / max(1, len(U)), 3), strat_rd=strat(U, kd),
                   ci95=[bs[int(.025 * len(bs))], bs[int(.975 * len(bs))]] if bs else None)
Path(outp).write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("run", "lookup") if k in out}, indent=1))
