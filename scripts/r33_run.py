import json, pickle, re, sys, zlib, collections
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
DRY = "--dry" in sys.argv
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
rows = pickle.load(open(W / "r5_calls.pkl", "rb")); sp = json.loads((W / "toolfail_split.json").read_text())
tr = [r for r in rows if r["cts"] <= sp["until"] and r["started"] < sp["cutoff"]]
te = [r for r in rows if r["cts"] <= sp["until"] and r["started"] >= sp["cutoff"]]
S = lambda r: r["profile"] + "/" + r["sid"]
if DRY:
    f0 = lambda r: zlib.crc32(S(r).encode()) % 5 == 0
    te = [r for r in tr if f0(r)]; tr = [r for r in tr if not f0(r)]
assert not ({S(r) for r in tr} & {S(r) for r in te})
if not DRY: assert len(te) == 47951
FR = re.compile(r"(?s)^(?!.*\b(ssh|scp|rsync)\b).*\bfind\s+(/|~|\$HOME|/Users/\w+|/Users/\w+/(workspace|\.hermes))(\s|/\s|$)|\bmdfind\b")
def cmd(r):
    try:
        d = json.loads(r["args"]); return str(d.get("command") or d.get("code") or "")
    except Exception: return r["args"]
isfr = lambda r: r["tool"] == "terminal" and bool(FR.search(cmd(r)))
txt = lambda r: r["tool"] + " " + r["source"] + " " + r["args"]
ytr = np.array([r["cls"] == "tool_timeout" for r in tr])
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
X = vec.fit_transform([txt(r) for r in tr])
clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, ytr)
lr = clf.predict_proba(vec.transform([txt(r) for r in te]))[:, 1]
g = ytr.mean(); c = collections.defaultdict(lambda: [0, 0])
for r, y in zip(tr, ytr):
    k = (r["tool"], r["source"]); c[k][0] += int(y); c[k][1] += 1
pri = np.array([(c[(r["tool"], r["source"])][0] + 5 * g) / (c[(r["tool"], r["source"])][1] + 5) for r in te])
pri += np.random.default_rng(0).random(len(pri)) * 1e-9
sid = np.array([S(r) for r in te]); gap = np.array([r["gap"] for r in te]) / 3600
order = sorted(range(len(te)), key=lambda i: te[i]["cts"]); seen = set(); pos = np.zeros(len(te), bool)
for i in order:
    r = te[i]
    if r["cls"] == "tool_timeout" and S(r) not in seen:
        seen.add(S(r)); pos[i] = not isfr(r)
cap = int(0.005 * len(te))
def fire(s):
    m = np.zeros(len(s), bool); m[np.argsort(-s, kind="stable")[:cap]] = True; return m
F = {"prior": fire(pri), "lr": fire(lr)}
trargs = {r["args"] for r in tr}
frtt = np.array([r["cls"] == "tool_timeout" and isfr(r) for r in te])
def stat(m):
    h = m & pos
    return dict(fires=int(m.sum()), hits=int(h.sum()), prec=float(h.sum() / m.sum()), hours=float(gap[h].sum()),
                verbatim_in_train=int(sum(te[i]["args"] in trargs for i in np.where(h)[0])), fr_tt_fires=int((m & frtt).sum()))
out = dict(dry=DRY, n_test=len(te), N_pos=int(pos.sum()), cap=cap, prior=stat(F["prior"]), lr=stat(F["lr"]))
us = np.unique(sid); idx = {s: np.where(sid == s)[0] for s in us}
d = (F["lr"] & pos).astype(int) - (F["prior"] & pos).astype(int)
per = np.array([d[idx[s]].sum() for s in us]); R = np.random.default_rng(1)
bs = [per[R.integers(0, len(us), len(us))].sum() for _ in range(1000)]
out["diff"] = int(d.sum()); out["diff_ci"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
out["bar_met"] = bool(out["diff_ci"][0] > 0 and out["lr"]["hits"] >= 5)
print(json.dumps(out, indent=1)); Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
