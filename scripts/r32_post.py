import json, pickle, re, sys, zlib, collections
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
rows = pickle.load(open(W / "r5_calls.pkl", "rb"))
sp = json.loads((W / "toolfail_split.json").read_text())
tr = [r for r in rows if r["cts"] <= sp["until"] and r["started"] < sp["cutoff"]]
FR = re.compile(r"(?s)^(?!.*\b(ssh|scp|rsync)\b).*\bfind\s+(/|~|\$HOME|/Users/\w+|/Users/\w+/(workspace|\.hermes))(\s|/\s|$)|\bmdfind\b")
def cmd(r):
    try:
        d = json.loads(r["args"]); return str(d.get("command") or d.get("code") or "")
    except Exception: return r["args"]
fr = np.array([r["tool"] == "terminal" and bool(FR.search(cmd(r))) for r in tr])
y = np.array([r["cls"] == "tool_timeout" for r in tr]); gap = np.array([r["gap"] for r in tr]) / 3600
txt = [r["tool"] + " " + r["source"] + " " + r["args"] for r in tr]
sid = np.array([r["profile"] + "/" + r["sid"] for r in tr])
fold = np.array([zlib.crc32(s.encode()) % 5 for s in sid])
ts = [(r["tool"], r["source"]) for r in tr]
pri = np.zeros(len(tr)); lr = np.zeros(len(tr)); rng = np.random.default_rng(0)
for f in range(5):
    a = np.where(fold != f)[0]; b = np.where(fold == f)[0]
    g = y[a].mean(); c = collections.defaultdict(lambda: [0, 0])
    for i in a:
        c[ts[i]][0] += int(y[i]); c[ts[i]][1] += 1
    for i in b:
        n = c[ts[i]]; pri[i] = (n[0] + 5 * g) / (n[1] + 5)
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
    X = vec.fit_transform([txt[i] for i in a])
    clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, y[a])
    lr[b] = clf.predict_proba(vec.transform([txt[i] for i in b]))[:, 1]
    print("fold", f, flush=True)
pri += rng.random(len(pri)) * 1e-9
cap = int(0.005 * len(tr))
def fire(s):
    m = np.zeros(len(s), bool); m[np.argsort(-s, kind="stable")[:cap]] = True; return m
F = {"prior": fire(pri), "lr": fire(lr)}
pos = y & ~fr
def stat(m):
    return dict(fires=int(m.sum()), hits_nonfr=int((m & pos).sum()), hits_fr=int((m & y & fr).sum()), prec=float((m & y).sum() / m.sum()), hours_nonfr=float(gap[m & pos].sum()), recall_nonfr=float((m & pos).sum() / pos.sum()))
out = dict(train=len(tr), cap=cap, pos_nonfr=int(pos.sum()), prior=stat(F["prior"]), lr=stat(F["lr"]))
us = np.unique(sid); idx = {s: np.where(sid == s)[0] for s in us}
d = (F["lr"] & pos).astype(int) - (F["prior"] & pos).astype(int)
per = np.array([d[idx[s]].sum() for s in us]); R = np.random.default_rng(1); bs = []
for _ in range(1000):
    bs.append(per[R.integers(0, len(us), len(us))].sum())
out["diff"] = int(d.sum()); out["diff_ci"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
out["per_fold_lr_hits"] = [int((F["lr"] & pos & (fold == f)).sum()) for f in range(5)]
out["bar_met"] = bool(out["diff_ci"][0] > 0 and out["lr"]["hits_nonfr"] >= 40)
import collections as C
post = {}
first = np.zeros(len(tr), bool); seen = set()
for i in np.argsort([float(r["cts"]) for r in tr]):
    if y[i] and sid[i] not in seen:
        first[i] = True; seen.add(sid[i])
args = [r["args"] for r in tr]
for name in ("lr", "prior"):
    h = np.where(F[name] & pos)[0]; s = C.Counter(sid[h])
    post[name] = dict(hits=len(h), sessions=len(s), max_per_session=max(s.values()) if s else 0, first_in_session=int(first[h].sum()))
pa = C.defaultdict(set)
for i in np.where(y)[0]:
    pa[args[i]].add(sid[i])
h = np.where(F["lr"] & pos)[0]
post["lr"]["args_identical_to_positive_in_other_session"] = int(sum(1 for i in h if pa[args[i]] - {sid[i]}))
post["lr"]["args_identical_other_session_other_fold"] = int(sum(1 for i in h if any(zlib.crc32(s.encode()) % 5 != fold[i] for s in pa[args[i]])))
post["lr"]["fr_first_in_session"] = int((first & F["lr"] & y & fr).sum())
post["total_first_in_session_nonfr_pos"] = int((first & pos).sum())
print(json.dumps(post, indent=1)); Path(sys.argv[1]).write_text(json.dumps(post, indent=1))
