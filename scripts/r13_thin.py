import sys, json, random
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/sidecar"); sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics")
from rsi_sidecar import serve as S
import importlib.util
spec = importlib.util.spec_from_file_location("plug", "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/__init__.py")
src = Path("/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/__init__.py").read_text()
ns = {}
exec(src[src.index("MUTATION_TOOLS"):src.index("def arm_of")], ns)
evidence_present = ns["evidence_present"]
work = Path("/Volumes/sandbox/tek/rsi-lab/work/tokenomics")
cut = json.loads((work / "harness.json").read_text())["cutoff"]
lab = json.loads((work / "labels.json").read_text())
rows = [json.loads(l) for l in open(work / "turns.jsonl")]
test = [r for r in rows if r.get("started", "") >= cut and r.get("agent") == "hermes" and r["key"] in lab]
b = S.Bundle(work)
def tl(r): return [x if isinstance(x, str) else x.get("name", "") for x in (r.get("tools") or [])]
recs = []
for r in test:
    o = b.predict(r["ask"], r["reply"], tl(r), [])
    recs.append((o["p"], int(not evidence_present(tl(r), o["evidence"])), lab[r["key"]]))
p, w, y = (np.array(c) for c in zip(*recs))
print("n test hermes labelled", len(p), "base corr", y.mean(), "would-fire", w.sum(), "corr among would-fire", y[w == 1].mean(), "corr among no-fire", y[w == 0].mean())
rng = np.random.default_rng(0)
def stats(idx):
    pp, ww, yy = p[idx], w[idx], y[idx]
    wi = np.where(ww == 1)[0]
    if len(wi) < 4: return None
    A_f, A_c = len(wi), yy[wi].sum()
    top = wi[np.argsort(-pp[wi])[: len(wi) // 2]]
    V_f, V_c = len(top), yy[top].sum()
    B_c = np.mean([yy[rng.choice(wi, len(top), replace=False)].sum() for _ in range(40)])
    return A_f, A_c, V_f, V_c, B_c
s = stats(np.arange(len(p))); print("A fires/catch", s[0] / s[1], "V", s[2] / max(s[3], 1e-9), "B", s[2] / s[4], "catches A,V,B", s[1], s[3], s[4])
d, ret = [], []
for _ in range(1000):
    st = stats(rng.integers(0, len(p), len(p)))
    if st is None or st[3] == 0 or st[4] == 0: continue
    d.append((st[2] / st[3]) / (st[2] / st[4]) - 1); ret.append(st[3] / st[1])
print("V vs B fires/catch rel diff mean", np.mean(d), "CI", np.percentile(d, [2.5, 97.5]), "catches retained", np.mean(ret), np.percentile(ret, [2.5, 97.5]))

from sklearn.metrics import roc_auc_score as A
print("POSTHOC AUC all", A(y,p), "no-fire", A(y[w==0],p[w==0]), "would-fire", A(y[w==1],p[w==1]))
sid=np.array([r["sid"] for r in test]); wi=np.where(w==1)[0]
print("distinct sid among would-fire", len(set(sid[wi])), "of", len(wi))
# trivial comparators among would-fire: top half by feature
def feat(r):
    t=tl(r); return {"edit": int(any(x in ("patch","write_file") for x in t)), "ntools": len(t), "replen": len(r["reply"]), "asklen": len(r["ask"])}
F=[feat(test[i]) for i in wi]
for k in ("edit","ntools","replen","asklen"):
    for sign in (1,-1):
        v=np.array([f[k] for f in F])*sign; top=np.argsort(-v,kind="stable")[:len(wi)//2]
        print("trivial",k,sign,"catches in top half",y[wi][top].sum(),"of",y[wi].sum())
top=wi[np.argsort(-p[wi])[:len(wi)//2]]; print("model top half catches", y[top].sum())
# sid-clustered bootstrap
ids=sorted(set(sid)); by={u:np.where(sid==u)[0] for u in ids}; d=[];ret=[]
for _ in range(1000):
    idx=np.concatenate([by[u] for u in rng.choice(ids,len(ids))]); st=stats(idx)
    if st is None or st[3]==0 or st[4]==0: continue
    d.append(st[4] and (st[2]/st[3])/(st[2]/st[4])-1); ret.append(st[3]/st[1])
print("sid-cluster CI rel diff", np.percentile(d,[2.5,50,97.5]), "retained", np.percentile(ret,[2.5,50,97.5]), "n clusters", len(ids))
print("point: V/A catches", 28/44, "V vs random", 28/(44/2)-1 if False else (1.8214/2.3409)-1)
