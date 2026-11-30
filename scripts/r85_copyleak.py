"""R85 PREREG (committed before the count). Frozen split (harness.json), rows via harness.load.
Question: do text copies across the train/test cutoff leak into the harness?
Seen before this prereg: within-train and within-test duplicate ask/next counts over all turns; distinct keys ==
turns (11193; sources.collect drops equal keys, so exact-key copies are 0 by construction); r3 found 0 sessions
straddling the cutoff; r31 post hoc excluded test rows by repeated `next` alone (T1 lift, no length floor).
Definitions (norm = lowercase, runs of non-word chars -> one space, stripped; full string):
 (a) straddle: a labelled test row whose sid also has a labelled train row.
 (b) pair copy: a labelled test row whose (norm ask, norm next) equals that of a labelled train row of another sid,
     both fields >= 40 chars. The reply may differ.
GATE: |a union b| >= 20 labelled test rows. Not met -> DROP (clean under these two definitions), no AUC computed.
Met -> metric T3 'base emb' AUC (same LogisticRegression as harness.run, fit once on all train): full test minus test
with those rows masked (no refit); full AUC must reproduce 0.554 +-0.002. Session bootstrap, 2000 reps, seed 0.
KEEP (leak material): delta >= +0.02 and CI lower > 0. DROP: CI upper < +0.02. Else INCONCLUSIVE.
usage: python -B r85_copyleak.py <work> <out.json>"""
import collections
import json
import re
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import harness as H, labels as L
from rsi_sidecar.__main__ import turns_of

work, out = Path(sys.argv[1]), Path(sys.argv[2])
d = H.load(work, turns_of(work), L.load(work / "labels.json"))


def norm(s):
    return re.sub(r"\W+", " ", s.lower()).strip()


train = collections.defaultdict(set)
train_sids = set()
for t, te in zip(d.turns, d.test):
    if not te:
        train_sids.add(t.sid)
        train[(norm(t.ask), norm(t.next))].add(t.sid)
a = np.array([bool(te) and t.sid in train_sids for t, te in zip(d.turns, d.test)])
b = np.zeros(len(d.turns), bool)
for i, (t, te) in enumerate(zip(d.turns, d.test)):
    k = (norm(t.ask), norm(t.next))
    b[i] = bool(te) and min(map(len, k)) >= 40 and bool(train.get(k, set()) - {t.sid})
u = a | b
te = d.test
res = {"train_rows": int((~te).sum()), "test_rows": int(te.sum()), "test_corrections": int(d.y[te].sum()),
       "a_straddle": int(a.sum()), "b_pair_copy": int(b.sum()), "union": int(u.sum()),
       "union_corrections": int(d.y[u].sum()), "gate_met": bool(u.sum() >= 20)}
if res["gate_met"]:
    tr = ~te
    p = LogisticRegression(C=0.3, max_iter=4000, class_weight="balanced").fit(d.base[tr], d.y[tr]).predict_proba(d.base[te])[:, 1]
    y, keep = d.y[te], ~u[te]
    sid = np.array([t.sid for t, f in zip(d.turns, te) if f])
    full, masked = roc_auc_score(y, p), roc_auc_score(y[keep], p[keep])
    assert abs(full - 0.554) <= 0.002, full
    rng = np.random.default_rng(0)
    ids = {s: np.where(sid == s)[0] for s in np.unique(sid)}
    names, diffs = list(ids), []
    for _ in range(2000):
        i = np.concatenate([ids[names[j]] for j in rng.integers(0, len(names), len(names))])
        k = i[keep[i]]
        diffs.append(roc_auc_score(y[i], p[i]) - roc_auc_score(y[k], p[k]))
    res.update(auc_full=float(full), auc_masked=float(masked), delta=float(full - masked),
               ci=[float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))])
out.write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
