import gzip, hashlib, json, sys, time, collections
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from rsi_sidecar import toolfail as T
from rsi_sidecar.harness import recall_at

W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
sp = json.load(open(W / "toolfail_split.json"))
end = time.time() - 3600
out = W / "r60_rows.jsonl.gz"
r23max = max(json.loads(l)["started"] for l in gzip.open(W / "r23_rows.jsonl.gz", "rt"))
if not out.exists():
    allrows = []
    for p in ("tek", "poteto", "pc"):
        allrows += T.extract(str(Path.home() / ".hermes/profiles" / p / "state.db"), p)
    new = sorted((r for r in allrows if r["started"] > r23max and r["ts"] <= end), key=lambda r: r["ts"])
    with gzip.open(out, "wt") as f:
        for r in new:
            f.write(json.dumps(r) + "\n")
sha = hashlib.sha256(out.read_bytes()).hexdigest()[:16]
new = [json.loads(l) for l in gzip.open(out, "rt")]
tr_rows = [json.loads(l) for l in gzip.open(W / "toolfail_rows.jsonl.gz", "rt")]
tr_rows = [r for r in tr_rows if r["ts"] <= sp["until"] and r["started"] < sp["cutoff"]]
ytr = np.array([r["cls"] is not None for r in tr_rows])
keep = np.ones(len(new), bool)
seen = set()
for i, r in enumerate(new):
    if r["cls"]:
        k = (r["profile"], r["sid"], r["cls"])
        if k in seen:
            keep[i] = False
        seen.add(k)
new = [r for r, k in zip(new, keep) if k]
y = np.array([r["cls"] is not None for r in new])
print("window calls", len(new), "positives", int(y.sum()), flush=True)
if y.sum() < 150:
    Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r60_out.json").write_text(
        json.dumps({"sha": sha, "calls": len(new), "positives": int(y.sum()), "gate": "FAIL <150"}))
    sys.exit(0)
cnt = collections.defaultdict(lambda: [0, 0])
for r, yy in zip(tr_rows, ytr):
    c = cnt[(r["tool"], r["source"])]
    c[0] += int(yy)
    c[1] += 1
g = ytr.mean()
prior = np.array([(cnt[(r["tool"], r["source"])][0] + 5 * g) / (cnt[(r["tool"], r["source"])][1] + 5) for r in new])
prior = prior + np.random.default_rng(0).random(len(prior)) * 1e-9
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
X = vec.fit_transform([T.text(r) for r in tr_rows])
clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, ytr)
p = clf.predict_proba(vec.transform([T.text(r) for r in new]))[:, 1]
sess = np.array([f"{r['profile']}/{r['sid']}" for r in new])
members = [np.where(sess == s)[0] for s in np.unique(sess)]


def ci(pt, reps=500, seed=1):
    rng = np.random.default_rng(seed)
    o = []
    for _ in range(reps):
        idx = np.concatenate([members[j] for j in rng.integers(0, len(members), len(members))])
        if y[idx].sum():
            o.append(recall_at(y[idx], pt[idx]))
    return [float(np.percentile(o, 2.5)), float(np.percentile(o, 97.5))]


res = {"sha": sha, "train_rows": len(tr_rows), "test_calls": len(new), "positives": int(y.sum()), "sessions": len(members),
       "classes": dict(collections.Counter(r["cls"] for r in new if r["cls"])),
       "prior": {"r10": float(recall_at(y, prior)), "ci": ci(prior)}, "lr": {"r10": float(recall_at(y, p)), "ci": ci(p)},
       "lr@5%": float(recall_at(y, p, 0.05)), "prior@5%": float(recall_at(y, prior, 0.05))}
k = int(np.ceil(0.10 * len(p)))
top = np.argsort(-p)[:k]
res["fires10"] = int(k)
res["hits10"] = int(y[top].sum())
res["false_nudge_share"] = float(1 - y[top].mean())
pc = {}
for c in set(r["cls"] for r in new if r["cls"]):
    m = np.array([r["cls"] == c for r in new])
    pc[c] = [int(m.sum()), int(np.isin(np.where(m)[0], top).sum())]
res["per_class_pos_hit"] = pc
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r60_out.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
