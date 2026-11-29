import json, pickle, re, random, sys, collections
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
FR = re.compile(r"(?s)^(?!.*\b(ssh|scp|rsync)\b).*\bfind\s+(/|~|\$HOME|/Users/\w+|/Users/\w+/(workspace|\.hermes))(\s|/\s|$)|\bmdfind\b")
def parse(r):
    try:
        d = json.loads(r["args"]); return str(d.get("command") or d.get("code") or ""), d.get("timeout"), bool(d.get("background"))
    except Exception:
        return r["args"], None, False
def fam(c):
    if re.search(r"\b(ssh|scp|rsync)\b", c): return "ssh"
    if re.search(r"\b(sleep\s+\d{2,}|poll|wait)\b", c): return "sleep_poll"
    if re.search(r"\b(find|grep -r\w*|rg|du|mdfind|ls -R)\b", c): return "scan"
    if re.search(r"\b(python3?|node|bash|sh|\./\S+)\b", c): return "job_script"
    return "other"
def first(c):
    c = re.sub(r"^\s*(cd\s+\S+\s*(&&|;)\s*)+", "", c)
    c = re.sub(r"^\s*(sudo\s+|env\s+|(\w+=\S+\s+)+)", "", c)
    m = re.match(r"\s*(\S+)", c); return (m.group(1) if m else "")[:30]
def key(r):
    c, to, bg = parse(r)
    tb = "none" if not to else ("le120" if float(to) <= 120 else "gt120")
    return (r["tool"], fam(c), first(c), tb, bg)
def isfr(r): return r["tool"] == "terminal" and bool(FR.search(parse(r)[0]))
y_tr = np.array([r["cls"] == "tool_timeout" for r in tr]); y_te = np.array([r["cls"] == "tool_timeout" for r in te])
n = collections.Counter(); h = collections.Counter()
for r, y in zip(tr, y_tr):
    if isfr(r): continue
    k = key(r); n[k] += 1; h[k] += int(y)
rules = {k for k in n if n[k] >= 15 and h[k] / n[k] >= 0.30}
print("rules", len(rules), [(k, n[k], h[k]) for k in sorted(rules)][:30])
fired = np.array([key(r) in rules and not isfr(r) for r in te]); N = int(fired.sum())
text = lambda r: f"{r['tool']} {r['source']} {r['args'][:500]}"
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(vec.fit_transform([text(r) for r in tr]), y_tr)
s = clf.decision_function(vec.transform([text(r) for r in te]))
lr = np.zeros(len(te), bool); lr[np.argsort(-s)[:N]] = True
gap = np.array([r["gap"] for r in te]) / 3600
def st(f):
    hh = f & y_te; return dict(fires=int(f.sum()), hits=int(hh.sum()), prec=float(hh.sum() / max(1, f.sum())), hours=float(gap[hh].sum()), recall=float(hh.sum() / y_te.sum()))
res = dict(test_calls=len(te), fire_rate=N / len(te), positives=int(y_te.sum()), pos_hours=float(gap[y_te].sum()), rule=st(fired), lr=st(lr),
           rules=[[list(map(str, k)), n[k], h[k]] for k in sorted(rules, key=str)])
keys = [(r["profile"], r["sid"]) for r in te]; idx = collections.defaultdict(list)
for i, k in enumerate(keys): idx[k].append(i)
uk = list(idx); random.seed(0); d = []
for _ in range(2000):
    ii = [i for k in random.choices(uk, k=len(uk)) for i in idx[k]]
    d.append(int((fired[ii] & y_te[ii]).sum()) - int((lr[ii] & y_te[ii]).sum()))
res["diff_ci"] = [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]
cnt = collections.Counter(str(key(r)) for r, f, y in zip(te, fired, y_te) if f and y); res["hit_keys"] = cnt.most_common(8)
print(json.dumps(res, indent=1)); Path(sys.argv[1]).write_text(json.dumps(res, indent=1))
