"""r8b: r8 rerun with text-leak filter (drop new turns whose ask/next text equals any test ask/next) and a
steps-matched control (base + same number of resampled OLD train rows). 5 seeds paired.
usage: python -I r8b_jepa_refresh.py <sidecar_dir> <work_dir> <out.json>"""
import json, sys
import numpy as np
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from rsi_sidecar import harness as H, model as M, labels as L
from rsi_sidecar.__main__ import turns_of
from rsi_sidecar.sources import Turn
from sklearn.cluster import KMeans

work = Path(sys.argv[2])
d = H.load(work, turns_of(work), L.load(work / "labels.json"))
tr, te = ~d.test, d.test
test_sids = {t.sid for t, f in zip(d.turns, te) if f}
ta = {t.ask for t, f in zip(d.turns, te) if f}
tn = {t.next for t, f in zip(d.turns, te) if f}
tt = ta | tn
new = [Turn.from_json(l) for l in open(work / "r8/new_turns.jsonl")]
n0 = len(new)
new = [t for t in new if t.sid not in test_sids and t.ask not in tt and t.next not in tt]
print("new", n0, "after exclusions", len(new), flush=True)
vocab = M.tool_vocab(d.turns)
e = M.embed_turns(new)
xn = np.hstack([e["ask"], e["reply"], M.tool_counts(new, vocab)])
yn = e["next"]
nxt = H.unit(d.emb["next"])
bank = np.where(tr & (d.y == 1))[0]
q = np.where(te & (d.y == 1))[0]
truth = nxt[q]
km = KMeans(H.N_MODES, n_init=10, random_state=0).fit(nxt[bank])
tm = km.predict(nxt[q])
cc = H.unit(km.cluster_centers_)
trn = np.where(tr)[0]


def ev(lat):
    p = bank[np.argsort(-(H.unit(lat[q]) @ nxt[bank].T), 1)[:, :H.K_RETRIEVE]]
    t1 = float(np.einsum("qd,qkd->qk", truth, nxt[p]).mean())
    r = np.argsort(-(H.unit(lat[q]) @ cc.T), 1)
    return t1, float((r[:, 0] == tm).mean()), float((r[:, :3] == tm[:, None]).any(1).mean())


res = {}
for obj in ("mse", "nce"):
    for arm in ("base", "var", "ctrl"):
        rows = []
        for s in range(5):
            if arm == "base":
                x, y = d.base[tr], d.emb["next"][tr]
            elif arm == "var":
                x, y = np.vstack([d.base[tr], xn]), np.vstack([d.emb["next"][tr], yn])
            else:
                ii = np.random.default_rng(100 + s).choice(trn, len(new))
                x, y = np.vstack([d.base[tr], d.base[ii]]), np.vstack([d.emb["next"][tr], d.emb["next"][ii]])
            rows.append(ev(M.train(x, y, objective=obj, seed=s).predict(d.base)))
            print(obj, arm, s, rows[-1], flush=True)
        res[f"{obj}_{arm}"] = rows
res["n_new_used"] = len(new)
Path(sys.argv[3]).write_text(json.dumps(res, indent=1))
for obj in ("mse", "nce"):
    b, v, c = (np.array(res[f"{obj}_{a}"]) for a in ("base", "var", "ctrl"))
    for nm, o in (("var-base", v - b), ("ctrl-base", c - b), ("var-ctrl", v - c)):
        print(obj, nm, "diff", o.mean(0).round(4), "se", (o.std(0, ddof=1) / np.sqrt(len(o))).round(4))
