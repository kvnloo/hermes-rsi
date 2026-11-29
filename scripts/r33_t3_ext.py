"""r33: external T3 check. usage: python -I r33_t3_ext.py <sidecar_dir> <work_dir> <p7_dir> <out.json>"""
import json, sys
import numpy as np
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from rsi_sidecar import harness as H, model as M, labels as L
from rsi_sidecar.__main__ import turns_of
from rsi_sidecar.sources import Turn

work, p7 = Path(sys.argv[2]), Path(sys.argv[3])
d = H.load(work, turns_of(work), L.load(work / "labels.json"))
tr, te = ~d.test, d.test
frozen_sids = {t.sid for t in d.turns}
T = [Turn.from_json(l) for l in open(p7 / "turns.jsonl")]
lab = json.load(open(p7 / "labels.json"))
keep = [t for t in T if t.sid not in frozen_sids]
print("p7", len(T), "after sid-drop", len(keep))
y = np.array([lab[t.key] for t in keep])
vocab = M.tool_vocab(d.turns)
e = M.embed_turns(keep)
x = np.hstack([e["ask"], e["reply"], M.tool_counts(keep, vocab)])
clf = LogisticRegression(C=0.3, max_iter=4000, class_weight="balanced").fit(d.base[tr], d.y[tr])
pt, px = clf.predict_proba(d.base[te])[:, 1], clf.predict_proba(x)[:, 1]
yt = d.y[te]
sid_t = np.array([t.sid for t, f in zip(d.turns, te) if f]); sid_x = np.array([t.sid for t in keep])


def boot(p, yy, sids, B=2000, seed=0):
    r = np.random.default_rng(seed); u = np.unique(sids); idx = {k: np.where(sids == k)[0] for k in u}; out = []
    for _ in range(B):
        i = np.concatenate([idx[k] for k in r.choice(u, len(u))])
        out.append(roc_auc_score(yy[i], p[i]) if 0 < yy[i].sum() < len(i) else np.nan)
    return np.array(out)


bt, bx = boot(pt, yt, sid_t), boot(px, y, sid_x)
ci = lambda a: [float(np.nanpercentile(a, 2.5)), float(np.nanpercentile(a, 97.5))]
res = dict(n_ext=len(keep), pos_ext=int(y.sum()), sessions_ext=int(len(set(sid_x))),
           auc_test=float(roc_auc_score(yt, pt)), auc_test_ci=ci(bt), auc_ext=float(roc_auc_score(y, px)), auc_ext_ci=ci(bx),
           gap=float(roc_auc_score(y, px) - roc_auc_score(yt, pt)), gap_ci=ci(bx - bt), ext_ci_width=float(ci(bx)[1] - ci(bx)[0]))
Path(sys.argv[4]).write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
