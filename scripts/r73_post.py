# POST HOC (not preregistered): session-bootstrap CIs on the frozen r73 window, 500 reps, seed 1.
import gzip, json, sys, collections
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from rsi_sidecar import toolfail as T

W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
sp = json.load(open(W / "toolfail_split.json"))
rd = lambda p: [json.loads(l) for l in gzip.open(p, "rt")]
allr = rd(W / "toolfail_rows.jsonl.gz")
tr = [r for r in allr if r["ts"] <= sp["until"] and r["started"] < sp["cutoff"]]
ytr = np.array([r["cls"] is not None for r in tr])
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
X = vec.fit_transform([T.text(r) for r in tr])
clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, ytr)
cut = 0.33588255988842325
fresh = rd(W / "r73_rows.jsonl.gz")
p = clf.predict_proba(vec.transform([T.text(r) for r in fresh]))[:, 1]
fire = p >= cut
cnt = collections.defaultdict(lambda: [0, 0])
for r, yy in zip(tr, ytr):
    c = cnt[(r["tool"], r["source"])]
    c[0] += int(yy)
    c[1] += 1
g = ytr.mean()
pr = np.array([(cnt[(r["tool"], r["source"])][0] + 5 * g) / (cnt[(r["tool"], r["source"])][1] + 5) for r in fresh])
k = int(fire.sum())
order = np.argsort(-(pr + np.random.default_rng(0).random(len(pr)) * 1e-9))[:k]
pk = np.zeros(len(fresh), bool)
pk[order] = True
seen, f = set(), np.zeros(len(fresh), bool)
for i, r in enumerate(fresh):
    if r["cls"]:
        key = (r["profile"], r["sid"], r["cls"])
        f[i] = key not in seen
        seen.add(key)
cls = np.array([r["cls"] or "" for r in fresh])
so = f & ~np.isin(cls, ["kevin_header", "timer_guard"])
sess = np.array([f"{r['profile']}/{r['sid']}" for r in fresh])
us = np.unique(sess)
mem = [np.where(sess == s)[0] for s in us]
rng = np.random.default_rng(1)
a, d, s_ = [], [], []
for _ in range(500):
    idx = np.concatenate([mem[j] for j in rng.integers(0, len(mem), len(mem))])
    fi = f[idx]
    if fi.sum() and so[idx].sum():
        a.append(fire[idx][fi].mean())
        d.append(fire[idx][fi].mean() - pk[idx][fi].mean())
        s_.append(fire[idx][so[idx]].mean())
ci = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
out = {"recall": float(fire[f].mean()), "recall_ci": ci(a), "diff_vs_prior_at_lr_rate": float(fire[f].mean() - pk[f].mean()),
       "diff_ci": ci(d), "seen_only": float(fire[so].mean()), "seen_only_ci": ci(s_), "sessions": len(us)}
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r73_post.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
