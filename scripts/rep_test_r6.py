"""R6 PRE-REGISTERED (train-only mining in rep_mine_r6.py chose def 'tool': best train precision 0.018 among defs with
>=15% train slow-hour coverage; head/sig cover <15%). Gate check (rep_gate_r6.py, train): repeats = 22% approval / 25% tool_timeout hours.
Hypothesis: the trigger "an earlier slow failure (approval_timeout/tool_timeout) in this session returned before this call, and this
call has the same tool" covers more held-out slow-class hours than a LR (char_wb 2-4 TF-IDF on tool+source+args[:500], label =
slow class, class_weight balanced, trained on train) fired on the SAME N test calls.
Unit: all test calls; slow = approval_timeout|tool_timeout. Test window only (tier change). Session bootstrap 2000.
KEEP: trigger hours-covered - LR hours-covered CI lower bound > 0. DROP: CI upper < 0. else INCONCLUSIVE (also if trigger hits < 10).
Post-hoc extras are labeled as such. Usage: python rep_test_r6.py <out_json>"""
import json, random, sys
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import rep_common_r6 as C
tr, te = C.load()
y_tr = np.array([r["cls"] in C.SLOW for r in tr]); y = np.array([r["cls"] in C.SLOW for r in te])
gap = np.array([r["gap"] for r in te]) / 3600
f_tr = np.array(C.triggers(te)["tool"])
N = int(f_tr.sum())
text = lambda r: f"{r['tool']} {r['source']} {r['args'][:500]}"
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(vec.fit_transform([text(r) for r in tr]), y_tr)
s = clf.decision_function(vec.transform([text(r) for r in te]))
f_lr = np.zeros(len(te), bool); f_lr[np.argsort(-s)[:N]] = True
keys = [(r["profile"], r["sid"]) for r in te]; uk = sorted(set(keys)); idx = {k: [] for k in uk}
for i, k in enumerate(keys): idx[k].append(i)
print("test calls", len(te), "slow", int(y.sum()), "hours", round(float(gap[y].sum()), 2), "N", N)


def st(f):
    h = f & y
    return dict(fires=int(f.sum()), hits=int(h.sum()), prec=float(h.sum() / max(1, f.sum())), hours=float(gap[h].sum()), recall=float(h.sum() / max(1, y.sum())))


res = {"N": N, "trigger": st(f_tr), "lr": st(f_lr), "slow": int(y.sum()), "slow_hours": float(gap[y].sum())}
rng = random.Random(0); dh, dhr = [], []
for _ in range(2000):
    ii = np.concatenate([idx[uk[rng.randrange(len(uk))]] for _ in range(len(uk))]).astype(int)
    a, b = f_tr[ii] & y[ii], f_lr[ii] & y[ii]
    dh.append(a.sum() - b.sum()); dhr.append(gap[ii][a].sum() - gap[ii][b].sum())
ci = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
res.update(diff_hits_ci=ci(dh), diff_hours_ci=ci(dhr), overlap_hits=int((f_tr & f_lr & y).sum()))
# post hoc: other definitions, LR-ranked inside the trigger, by-class split
T = C.triggers(te)
res["posthoc_defs"] = {d: st(np.array(v)) for d, v in T.items()}
res["posthoc_by_class"] = {c: dict(pos=int(sum(r["cls"] == c for r in te)), trig_hits=int(sum(f and r["cls"] == c for r, f in zip(te, f_tr))), lr_hits=int(sum(f and r["cls"] == c for r, f in zip(te, f_lr)))) for c in C.SLOW}
res["posthoc_trigger_sessions"] = len({keys[i] for i in np.where(f_tr)[0]})
print(json.dumps(res, indent=1)); Path(sys.argv[1]).write_text(json.dumps(res, indent=1))
