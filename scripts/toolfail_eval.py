"""Round-1 experiment: pre-call guard-failure gate. Usage: python -I toolfail_eval.py <work_dir> <out_json>"""
import collections
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import toolfail as T
from rsi_sidecar.harness import boot_ci, recall_at

work, out = Path(sys.argv[1]), Path(sys.argv[2])
H = Path.home() / ".hermes/profiles"
rows = []
if len(sys.argv) > 3:  # r21: optional frozen snapshot instead of the live DBs
    import gzip
    rows = [json.loads(l) for l in gzip.open(sys.argv[3], "rt")]
else:
    for p in ("tek", "poteto", "pc"):
        rows += T.extract(str(H / p / "state.db"), p)
split = work / "toolfail_split.json"
sp = json.loads(split.read_text()) if split.exists() else {}
if "until" not in sp:  # the DBs are live: freeze the end of the window once
    sp["until"] = max(r["ts"] for r in rows)
rows = [r for r in rows if r["ts"] <= sp["until"]]
rows.sort(key=lambda r: (r["ts"]))
if "cutoff" not in sp:
    starts = sorted({(r["profile"], r["sid"]): r["started"] for r in rows}.values())
    sp["cutoff"] = starts[int(len(starts) * 0.8)]
split.write_text(json.dumps(sp))
cutoff = sp["cutoff"]
print("split", sp)
print("rows", len(rows), "failures", sum(r["cls"] is not None for r in rows))
for pr in ("tek", "poteto", "pc"):
    print("  ", pr, "rows", sum(r["profile"] == pr for r in rows), "classified failures", sum(r["profile"] == pr and r["cls"] is not None for r in rows))
unk = collections.Counter(r["unk"] for r in rows if r["unk"])
print("UNCLASSIFIED error-like signatures (top 25):")
for s, n in unk.most_common(25):
    print("  ", n, s)
test = np.array([r["started"] >= cutoff for r in rows])
y = np.array([r["cls"] is not None for r in rows])

# drop test repeats: second+ failure of the same class in the same session
seen, keep = set(), np.ones(len(rows), bool)
for i, r in enumerate(rows):
    if r["cls"] and test[i]:
        k = (r["profile"], r["sid"], r["cls"])
        if k in seen:
            keep[i] = False
        seen.add(k)
tr = ~test
te = test & keep
yt = y[te]
print("train", tr.sum(), "pos", y[tr].sum(), "| test", te.sum(), "pos", yt.sum(), "| dropped repeats", (test & ~keep).sum())

# baseline: smoothed (tool, source) prior from train
cnt = collections.defaultdict(lambda: [0, 0])
for r, yy, t in zip(rows, y, tr):
    if t:
        cnt[(r["tool"], r["source"])][0] += int(yy); cnt[(r["tool"], r["source"])][1] += 1
g = y[tr].mean()
prior = np.array([(cnt[(r["tool"], r["source"])][0] + 5 * g) / (cnt[(r["tool"], r["source"])][1] + 5) for r in rows])
rng = np.random.default_rng(0)
prior_j = prior + rng.random(len(prior)) * 1e-9  # random tie-break

txt = [T.text(r) for r in rows]
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
X = vec.fit_transform([t for t, m in zip(txt, tr) if m])
Xall = vec.transform(txt)
clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, y[tr])
p_var = clf.predict_proba(Xall)[:, 1]

UNSUP = {c for c in {r["cls"] for r in rows if r["cls"]} if sum(1 for r, t in zip(rows, tr) if t and r["cls"] == c) < 20}
print("classes with <20 train rows (unsupported):", sorted(UNSUP))
cls_arr = np.array([r["cls"] or "" for r in rows])[te]
sup = ~np.isin(cls_arr, list(UNSUP))  # test rows that are not an unsupported-class failure
slow = np.isin(cls_arr, ["approval_timeout", "tool_timeout"])


def metrics(p, name):
    pt = p[te]
    order = np.argsort(-pt)
    res = {"auc": float(roc_auc_score(yt, pt))}
    for frac in (0.02, 0.05, 0.10):
        k = max(1, int(len(pt) * frac))
        top = order[:k]
        m = np.zeros(len(pt), bool); m[top] = True
        res[f"@{int(frac*100)}%"] = {"recall": float(yt[top].sum() / yt.sum()),
                                     "recall_supported_classes": float((m & yt & sup).sum() / (yt & sup).sum()),
                                     "recall_slow(approval+tool_timeout)": float((m & slow).sum() / slow.sum()),
                                     "false_nudge_share": float((~yt[top]).sum() / k), "false_pos_rate": float((m & ~yt).sum() / (~yt).sum())}
    res["recall@10% CI"] = boot_ci(lambda i: recall_at(yt[i], pt[i]), len(yt))
    top = order[:max(1, int(len(pt) * 0.10))]
    thr_mask = np.zeros(len(pt), bool); thr_mask[top] = True
    # per class recall at same threshold
    cl = collections.defaultdict(lambda: [0, 0, 0])
    idx = np.where(te)[0]
    for j, i in enumerate(idx):
        c = rows[i]["cls"]
        if c:
            cl[c][1] += 1; cl[c][0] += int(thr_mask[j])
    for c in {r["cls"] for r in rows if r["cls"]}:
        cl[c][2] = int(sum(1 for r, t in zip(rows, tr) if t and r["cls"] == c))
    res["per_class"] = {c: {"hit": v[0], "test_n": v[1], "train_n": v[2]} for c, v in cl.items()}
    print(name)
    for k, v in res.items():
        if k != "per_class":
            print("   ", k, v)
    return res

R = {"n_rows": len(rows), "cutoff": cutoff, "train": int(tr.sum()), "test": int(te.sum()), "test_pos": int(yt.sum()),
     "train_pos": int(y[tr].sum()), "dropped_repeats": int((test & ~keep).sum()),
     "random_recall": 0.10,
     "prior(tool,source)": metrics(prior_j, "prior"), "tfidf-LR": metrics(p_var, "tfidf")}
print(f"{'class':24s} {'train':>6s} {'test':>5s} {'prior':>6s} {'tfidf':>6s}")
for c, v in sorted(R["tfidf-LR"]["per_class"].items(), key=lambda kv: -kv[1]["test_n"]):
    b = R["prior(tool,source)"]["per_class"].get(c, {"hit": 0})
    print(f"{c:24s} {v['train_n']:6d} {v['test_n']:5d} {b['hit']:6d} {v['hit']:6d}")
out.write_text(json.dumps(R, indent=1))
