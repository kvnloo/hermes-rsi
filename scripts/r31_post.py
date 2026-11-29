"""r31 post hoc (after advisor review): gap CI, hermes-only test, duplicate-next exclusion, unfiltered 999.
usage: python -I r31_post.py <sidecar_dir> <work_dir> <out.json>"""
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
tet = [t for t, f in zip(d.turns, te) if f]
trt = [t for t, f in zip(d.turns, tr) if f]
test_sids = {t.sid for t in tet}
tt = {t.ask for t in tet} | {t.next for t in tet}
allnew = [Turn.from_json(l) for l in open(work / "r8/new_turns.jsonl")]
vocab = M.tool_vocab(d.turns)
e = M.embed_turns(allnew)
xn = np.hstack([e["ask"], e["reply"], M.tool_counts(allnew, vocab)])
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
sid_t = np.array([t.sid for t in tet])
sid_n = np.array([t.sid for t in allnew])
ag_t = np.array([t.agent for t in tet])
keep_filter = np.array([t.sid not in test_sids and t.ask not in tt and t.next not in tt for t in allnew])
train_next = {t.next for t in trt}
from collections import Counter
cn = Counter(t.next for t in allnew)
ct_ = Counter(t.next for t in tet)
dup_new = np.array([t.next in train_next or cn[t.next] > 1 for t in allnew])
dup_te = np.array([t.next in train_next or ct_[t.next] > 1 for t in tet])


def ci(x, sids, B=2000):
    r = np.random.default_rng(0)
    u = np.unique(sids)
    idx = {k: np.where(sids == k)[0] for k in u}
    o = [x[np.concatenate([idx[k] for k in r.choice(u, len(u))])].mean() for _ in range(B)]
    return [float(np.percentile(o, 2.5)), float(np.percentile(o, 97.5))]


def gapci(a, sa, b, sb, B=2000):
    r = np.random.default_rng(1)
    ua, ub = np.unique(sa), np.unique(sb)
    ia = {k: np.where(sa == k)[0] for k in ua}
    ib = {k: np.where(sb == k)[0] for k in ub}
    o = [b[np.concatenate([ib[k] for k in r.choice(ub, len(ub))])].mean() - a[np.concatenate([ia[k] for k in r.choice(ua, len(ua))])].mean() for _ in range(B)]
    return [float(np.percentile(o, 2.5)), float(np.percentile(o, 97.5))]


def row(x, s):
    return {"n": int(len(x)), "lift": float(x.mean()), "ci": ci(x, s)}


f = keep_filter
herm = ag_t == "hermes"
res = {"test_all": row(lt, sid_t), "test_hermes": row(lt[herm], sid_t[herm]),
       "new_filtered841": row(ln[f], sid_n[f]), "new_all": row(ln, sid_n),
       "new_nodup": row(ln[f & ~dup_new], sid_n[f & ~dup_new]), "test_nodup": row(lt[~dup_te], sid_t[~dup_te]),
       "test_hermes_nodup": row(lt[herm & ~dup_te], sid_t[herm & ~dup_te]),
       "gap_new_minus_test_all": {"gap": float(ln[f].mean() - lt.mean()), "ci": gapci(lt, sid_t, ln[f], sid_n[f])},
       "gap_new_minus_test_hermes": {"gap": float(ln[f].mean() - lt[herm].mean()), "ci": gapci(lt[herm], sid_t[herm], ln[f], sid_n[f])},
       "ratio_new_over_test": float(ln[f].mean() / lt.mean()),
       "dup_share_new": float(dup_new[f].mean()), "dup_share_test": float(dup_te.mean())}
Path(sys.argv[3]).write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
