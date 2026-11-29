"""Round 1: can a local classifier replace the paid judge on confident turns?

Frozen split from harness.json (train < cutoff <= test). Thresholds are chosen on the
LAST 25% (by session start) of train, never on test. Agreement floor stated before
the run: >= 0.95 accuracy against the judge on auto-labelled items (and report
recall of corrections among them). Usage: judge_surrogate.py <work_dir>
"""
import json, sys
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

work = Path(sys.argv[1])
FLOOR = 0.95
turns = {}
for l in open(work / "turns.jsonl"):
    d = json.loads(l)
    turns[d["key"]] = d
labels = json.load(open(work / "labels.json"))
cutoff = json.load(open(work / "harness.json"))["cutoff"]
z = np.load(work / "emb.npz")
keys = z["keys"]
y = np.array([labels[k] for k in keys])
started = np.array([turns[k]["started"] for k in keys])
test = started >= cutoff
tr_idx = np.where(~test)[0]
order = tr_idx[np.argsort(started[tr_idx])]
cut = int(len(order) * 0.75)
fit_idx, cal_idx, te_idx = order[:cut], order[cut:], np.where(test)[0]
print(f"n={len(y)} fit={len(fit_idx)} cal={len(cal_idx)} test={len(te_idx)} test_pos_rate={y[te_idx].mean():.3f}")

def feats(name):
    if name == "next":
        return z["next"]
    if name == "next+reply":
        return np.hstack([z["next"], z["reply"]])
    if name == "next+ask+reply":
        return np.hstack([z["next"], z["ask"], z["reply"]])

def pick_band(p, yy, floor):
    """Widest (lo, hi) so that auto-labelled items (p<=lo ->0, p>=hi ->1) have accuracy >= floor on cal."""
    best = (0, -1.0, 2.0)
    cands = np.unique(np.round(np.quantile(p, np.linspace(0, 1, 201)), 4))
    for lo in cands:
        for hi in cands[cands >= lo]:
            m = (p <= lo) | (p >= hi)
            if m.sum() == 0:
                continue
            pred = (p >= hi).astype(int)
            acc = (pred[m] == yy[m]).mean()
            if acc >= floor and m.sum() > best[0]:
                best = (int(m.sum()), lo, hi)
    return best

res = {}
for name in ("next", "next+reply", "next+ask+reply"):
    X = feats(name)
    for C in (1.0,):
        clf = LogisticRegression(C=C, max_iter=4000).fit(X[fit_idx], y[fit_idx])
        pc, pt = clf.predict_proba(X[cal_idx])[:, 1], clf.predict_proba(X[te_idx])[:, 1]
        n, lo, hi = pick_band(pc, y[cal_idx], FLOOR + 0.01)  # +0.01 margin: cal->test shift
        m = (pt <= lo) | (pt >= hi)
        pred = (pt >= hi).astype(int)
        acc = float((pred[m] == y[te_idx][m]).mean()) if m.any() else float("nan")
        pos = y[te_idx] == 1
        res[name] = dict(auc=float(roc_auc_score(y[te_idx], pt)), lo=float(lo), hi=float(hi),
                         cal_auto_frac=n / len(cal_idx), test_auto_frac=float(m.mean()), test_auto_acc=acc,
                         auto_n=int(m.sum()), auto_pos=int(pred[m].sum()),
                         corr_recall_in_auto=float((pred[m & pos] == 1).mean()) if (m & pos).any() else float("nan"),
                         wrong=int((pred[m] != y[te_idx][m]).sum()),
                         pass_floor=bool(acc >= FLOOR))
        print(name, json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in res[name].items()}))
out = work.parent.parent / "tracks/tokenomics/results/r1_judge_surrogate.json"
out.write_text(json.dumps(res, indent=1))
