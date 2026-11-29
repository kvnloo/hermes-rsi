"""R5 PRE-REGISTERED (written after TRAIN-ONLY mining in tt_mine_r5.py, before any test-row evaluation; the
orientation profile tt_profile_r5.py/tt_family_r5.py saw all rows' families and test counts n=116 positives, 4.7 h).
Hypothesis: a one-line rule "terminal find (no ssh) rooted at /, ~, $HOME, /Users/<u>, /Users/<u>/workspace or
/Users/<u>/.hermes" (train: n=188, 80 hits, precision 0.43, 3.3 h) or `mdfind` flags tool_timeout calls on the frozen
test split with precision >= 0.25, and covers at least as many test tool_timeout calls/hours as the r1-style LR
(char_wb 2-4 TF-IDF -> LR on tool+source+args[:500], label tool_timeout) fired on the SAME number N of test calls.
Unit: ALL test terminal-or-any calls (no first-in-session dedup), same split/until as r1-r4, one extract (r5_calls.pkl).
Precision denominator = every matching test call incl. successes. Session bootstrap (2000) over (profile,sid).
KEEP: rule precision >= 0.25 AND (rule hits - LR hits) CI lower bound >= 0. DROP: precision < 0.25 or diff CI upper < 0.
INCONCLUSIVE: rule matches < 20 or rule hits < 10 on test.
Usage: python -I tt_test_r5.py <out_json>"""
import json, pickle, re, sys, random
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
rows = pickle.load(open(W / "r5_calls.pkl", "rb"))
sp = json.loads((W / "toolfail_split.json").read_text())
rows = [r for r in rows if r["cts"] <= sp["until"]]
tr = [r for r in rows if r["started"] < sp["cutoff"]]
te = [r for r in rows if r["started"] >= sp["cutoff"]]
NOSSH = r"(?s)^(?!.*\b(ssh|scp|rsync)\b)"
RULE = re.compile(NOSSH + r".*\bfind\s+(/|~|\$HOME|/Users/\w+|/Users/\w+/(workspace|\.hermes))(\s|/\s|$)")
MD = re.compile(r"\bmdfind\b")


def cmd(r):
    try:
        return str(json.loads(r["args"]).get("command") or "")
    except Exception:
        return r["args"]


def rule(r):
    if r["tool"] != "terminal":
        return False
    c = cmd(r)
    return bool(RULE.search(c) or MD.search(c))


def text(r):
    return f"{r['tool']} {r['source']} {r['args'][:500]}"


y_tr = np.array([r["cls"] == "tool_timeout" for r in tr])
y_te = np.array([r["cls"] == "tool_timeout" for r in te])
fired_rule = np.array([rule(r) for r in te])
N = int(fired_rule.sum())
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(vec.fit_transform([text(r) for r in tr]), y_tr)
s = clf.decision_function(vec.transform([text(r) for r in te]))
fired_lr = np.zeros(len(te), bool)
fired_lr[np.argsort(-s)[:N]] = True
gap = np.array([r["gap"] for r in te]) / 3600
keys = [(r["profile"], r["sid"]) for r in te]
uk = sorted(set(keys))
idx = {k: [] for k in uk}
for i, k in enumerate(keys):
    idx[k].append(i)
print("test calls", len(te), "positives", int(y_te.sum()), "hours", round(float(gap[y_te].sum()), 2), "N=", N)


def stats(f):
    h = f & y_te
    return dict(fires=int(f.sum()), hits=int(h.sum()), prec=float(h.sum() / max(1, f.sum())), hours=float(gap[h].sum()),
                recall=float(h.sum() / max(1, y_te.sum())))


res = {"N": N, "rule": stats(fired_rule), "lr": stats(fired_lr), "positives": int(y_te.sum())}
rng = random.Random(0)
dh, dhr, pr = [], [], []
for _ in range(2000):
    ii = np.concatenate([idx[uk[rng.randrange(len(uk))]] for _ in range(len(uk))]).astype(int)
    a, b = fired_rule[ii] & y_te[ii], fired_lr[ii] & y_te[ii]
    dh.append(a.sum() - b.sum()); dhr.append(gap[ii][a].sum() - gap[ii][b].sum())
    pr.append(a.sum() / max(1, fired_rule[ii].sum()))
ci = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
res.update(diff_hits_ci=ci(dh), diff_hours_ci=ci(dhr), rule_prec_ci=ci(pr))
res["overlap_hits"] = int((fired_rule & fired_lr & y_te).sum())
# per-source breakdown of rule hits and a sample of false fires
from collections import Counter
res["rule_by_source"] = {k: dict(fires=v) for k, v in Counter(r["source"] for r, f in zip(te, fired_rule) if f).items()}
res["rule_false_sample"] = [cmd(r)[:110] for r, f, y in zip(te, fired_rule, y_te) if f and not y][:8]
print(json.dumps(res, indent=1))
Path(sys.argv[1]).write_text(json.dumps(res, indent=1))
