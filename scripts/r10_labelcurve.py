"""Round 10 prereg: T3 gate label-saturation curve. Random subsample of TRAIN labels at 10/25/50/100%, 10 seeds,
frozen test untouched. Variants: 'base' and 'base+hist' (history clf also refit on the subsample).
Rule: SATURATED (stop labelling / active learning moot) if mean AUC(100%) - mean AUC(25%) < max(0.02, 2*sd across seeds at 25%)
and same for recall@10%; else SLOPE. Usage: r10_labelcurve.py <work>"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import harness as H, model as M
from rsi_sidecar.__main__ import turns_of
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

work = Path(sys.argv[1])
turns = turns_of(work)
labels = json.load(open(work / "labels.json"))
d = H.load(work, turns, labels)
tr, te = ~d.test, d.test
tri = np.where(tr)[0]
yt = d.y[te]
print("train", len(tri), "test", te.sum(), "test pos", yt.sum(), "train pos", d.y[tr].sum())


def gate(sub, variant):
    clf = M.CorrectionClassifier.fit(d.emb["next"][sub], d.y[sub])
    x = d.base
    if variant == "base+hist":
        x = np.hstack([x, M.history_features(d.turns, clf(d.emb["ask"]))])
    p = LogisticRegression(C=0.3, max_iter=4000, class_weight="balanced").fit(x[sub], d.y[sub]).predict_proba(x[te])[:, 1]
    return roc_auc_score(yt, p), H.recall_at(yt, p)


res = {}
for variant in ("base", "base+hist"):
    for frac in (0.1, 0.25, 0.5, 1.0):
        vals = []
        for s in range(10 if frac < 1 else 1):
            rng = np.random.default_rng(s)
            sub = tri if frac == 1.0 else np.sort(rng.choice(tri, int(len(tri) * frac), replace=False))
            vals.append(gate(sub, variant))
        v = np.array(vals)
        res[f"{variant}@{frac}"] = dict(n=int(len(tri) * frac), auc=float(v[:, 0].mean()), auc_sd=float(v[:, 0].std()),
                                        rec=float(v[:, 1].mean()), rec_sd=float(v[:, 1].std()))
        print(variant, frac, {k: round(x, 3) for k, x in res[f"{variant}@{frac}"].items()})
out = work.parent.parent / "tracks/tokenomics/results/r10_labelcurve.json"
out.write_text(json.dumps(res, indent=1))
