"""r31: label-free transfer of the base JEPA model to post-Nov-20 (tek-heavy) turns.
usage: python -I r31_transfer.py <sidecar_dir> <work_dir> <out.json>"""
import json, sys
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
ct = (pt * nxt[te]).sum(1)
cn = (pn * yn).sum(1)
bt = nxt[te] @ mean
bn = yn @ mean
sid_t = np.array([t.sid for t, f in zip(d.turns, te) if f])
sid_n = np.array([t.sid for t in new])


def boot(x, sids, B=2000):
    r = np.random.default_rng(0)
    u = np.unique(sids)
    idx = {k: np.where(sids == k)[0] for k in u}
    out = []
    for _ in range(B):
        ch = r.choice(u, len(u))
        out.append(x[np.concatenate([idx[k] for k in ch])].mean())
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]


res = {"n_test": int(te.sum()), "n_new": len(new), "sessions_test": len(set(sid_t)), "sessions_new": len(set(sid_n)),
       "cos_test": float(ct.mean()), "base_test": float(bt.mean()), "lift_test": float((ct - bt).mean()),
       "lift_test_ci": boot(ct - bt, sid_t),
       "cos_new": float(cn.mean()), "base_new": float(bn.mean()), "lift_new": float((cn - bn).mean()),
       "lift_new_ci": boot(cn - bn, sid_n)}
res["lift_gap"] = res["lift_new"] - res["lift_test"]
Path(sys.argv[3]).write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
