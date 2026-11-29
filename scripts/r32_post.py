"""r32: r31 transfer lift split by profile (tek / poteto). usage: python -I r32_transfer.py <sidecar_dir> <work_dir> <out.json>"""
import json, sys, sqlite3, os
import numpy as np
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from rsi_sidecar import harness as H, model as M, labels as L
from rsi_sidecar.__main__ import turns_of
from rsi_sidecar.sources import Turn

work = Path(sys.argv[2])
d = H.load(work, turns_of(work), L.load(work / "labels.json"))
tr, te = ~d.test, d.test
test_sids = {t.sid for t, f in zip(d.turns, te) if f}
tt = {t.ask for t, f in zip(d.turns, te) if f} | {t.next for t, f in zip(d.turns, te) if f}
new = [Turn.from_json(l) for l in open(work / "r8/new_turns.jsonl")]
new = [t for t in new if t.sid not in test_sids and t.ask not in tt and t.next not in tt]
dbs = {}
for p in ["tek", "poteto", "pc"]:
    dbs[p] = sqlite3.connect("file:" + os.path.expanduser("~/.hermes/profiles/") + p + "/state.db?mode=ro&immutable=1", uri=True)
prof = {}
for t in new:
    if t.sid not in prof:
        prof[t.sid] = [p for p in dbs if dbs[p].execute("select 1 from sessions where id=?", (t.sid,)).fetchone()]
pr = np.array([prof[t.sid][0] if len(prof[t.sid]) == 1 else "amb" for t in new])
vocab = M.tool_vocab(d.turns)
e = M.embed_turns(new)
xn = np.hstack([e["ask"], e["reply"], M.tool_counts(new, vocab)])
yn = H.unit(e["next"])
nxt = H.unit(d.emb["next"])
mean = H.unit(nxt[tr].mean(0, keepdims=True))[0]
pt, pn = [], []
for s in range(3):
    m = M.train(d.base[tr], d.emb["next"][tr], objective="mse", seed=s)
    pt.append(H.unit(m.predict(d.base[te])))
    pn.append(H.unit(m.predict(xn)))
pt, pn = H.unit(np.mean(pt, 0)), H.unit(np.mean(pn, 0))
lt = (pt * nxt[te]).sum(1) - nxt[te] @ mean
ln = (pn * yn).sum(1) - yn @ mean
sid_t = np.array([t.sid for t, f in zip(d.turns, te) if f])
sid_n = np.array([t.sid for t in new])


def draws(x, sids, B=2000):
    r = np.random.default_rng(0)
    u = np.unique(sids)
    idx = {k: np.where(sids == k)[0] for k in u}
    return np.array([x[np.concatenate([idx[k] for k in r.choice(u, len(u))])].mean() for _ in range(B)])


def ci(a):
    return [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]


ag = np.array([t.agent for t, f in zip(d.turns, te) if f])
vals, cnts = np.unique(ag, return_counts=True)
print("test agents", dict(zip(vals.tolist(), cnts.tolist())))
hm = ag == "hermes"
lt, sid_t = lt[hm], sid_t[hm]
print("post hoc: test restricted to hermes, n", len(lt))
dt = draws(lt, sid_t)
res = dict(n_new_pooled=len(new), lift_pooled=float(ln.mean()), lift_test=float(lt.mean()), lift_test_ci=ci(dt), profiles_amb=int((pr == "amb").sum()))
dr = dict()
for p in ["tek", "poteto"]:
    mk = pr == p
    dr[p] = draws(ln[mk], sid_n[mk])
    res[p] = dict(n=int(mk.sum()), sessions=int(len(set(sid_n[mk]))), lift=float(ln[mk].mean()), lift_ci=ci(dr[p]),
                  gap_vs_test=float(ln[mk].mean() - lt.mean()), gap_ci=ci(dr[p] - dt))
res["tek_minus_poteto"] = dict(gap=res["tek"]["lift"] - res["poteto"]["lift"], ci=ci(dr["tek"] - dr["poteto"]))
Path(sys.argv[3]).write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
