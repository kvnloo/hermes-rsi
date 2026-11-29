"""Opt-in eval tier (`eval --toolfail`): tool-failure gate on a frozen gzipped row snapshot.

Reads only work/toolfail_rows.jsonl.gz (never the live DBs once the snapshot exists) and work/toolfail_split.json.
Writes work/toolfail_report.json, separate from report.json, so `train`/retain (which read report.json T1) are untouched.
sklearn is imported inside run(). Logic mirrors scripts/toolfail_eval.py (round 1).
"""
from __future__ import annotations

import collections
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

from . import toolfail as T

PROFILES = ("tek", "poteto", "pc")


def snapshot(work: Path, root: Path | None = None) -> Path:
    """Extract once from the live DBs, bounded by split.until; frozen afterwards (existing file is never rewritten)."""
    out = work / "toolfail_rows.jsonl.gz"
    if out.exists():
        return out
    split = work / "toolfail_split.json"
    sp = json.loads(split.read_text()) if split.exists() else {}
    root = root or Path.home() / ".hermes/profiles"
    rows = []
    for p in PROFILES:
        rows += T.extract(str(root / p / "state.db"), p)
    if "until" not in sp:
        sp["until"] = max(r["ts"] for r in rows)
    rows = sorted((r for r in rows if r["ts"] <= sp["until"]), key=lambda r: r["ts"])
    if "cutoff" not in sp:
        starts = sorted({(r["profile"], r["sid"]): r["started"] for r in rows}.values())
        sp["cutoff"] = starts[int(len(starts) * 0.8)]
    split.write_text(json.dumps(sp))
    with gzip.open(out, "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    return out


def load(work: Path) -> tuple[list[dict], dict]:
    with gzip.open(work / "toolfail_rows.jsonl.gz", "rt") as f:
        rows = [json.loads(l) for l in f]
    return rows, json.loads((work / "toolfail_split.json").read_text())


def run(work: Path) -> dict:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from .harness import boot_ci, recall_at

    snap = snapshot(work)
    sha = hashlib.sha256(snap.read_bytes()).hexdigest()[:16]
    rows, sp = load(work)
    rows = [r for r in rows if r["ts"] <= sp["until"]]
    rows.sort(key=lambda r: r["ts"])
    cutoff = sp["cutoff"]
    test = np.array([r["started"] >= cutoff for r in rows])
    y = np.array([r["cls"] is not None for r in rows])
    seen, keep = set(), np.ones(len(rows), bool)
    for i, r in enumerate(rows):  # drop test repeats of a class already seen in the same session
        if r["cls"] and test[i]:
            k = (r["profile"], r["sid"], r["cls"])
            if k in seen:
                keep[i] = False
            seen.add(k)
    tr = ~test
    te = test & keep
    yt = y[te]
    cnt = collections.defaultdict(lambda: [0, 0])
    for r, yy, t in zip(rows, y, tr):
        if t:
            cnt[(r["tool"], r["source"])][0] += int(yy)
            cnt[(r["tool"], r["source"])][1] += 1
    g = y[tr].mean()
    prior = np.array([(cnt[(r["tool"], r["source"])][0] + 5 * g) / (cnt[(r["tool"], r["source"])][1] + 5) for r in rows])
    prior = prior + np.random.default_rng(0).random(len(prior)) * 1e-9
    txt = [T.text(r) for r in rows]
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
    X = vec.fit_transform([t for t, m in zip(txt, tr) if m])
    clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, y[tr])
    p_lr = clf.predict_proba(vec.transform(txt))[:, 1]

    sess = np.array([f"{r['profile']}/{r['sid']}" for r, m in zip(rows, te) if m])
    members = [np.where(sess == s)[0] for s in np.unique(sess)]

    def cluster_ci(pt, reps=500, seed=1):
        rng = np.random.default_rng(seed)
        out = []
        for _ in range(reps):
            idx = np.concatenate([members[j] for j in rng.integers(0, len(members), len(members))])
            if yt[idx].sum():
                out.append(recall_at(yt[idx], pt[idx]))
        return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]

    res = {"snapshot_sha256_16": sha, "n_rows": len(rows), "train": int(tr.sum()), "test": int(te.sum()),
           "test_pos": int(yt.sum()), "test_sessions": len(members)}
    for name, p in (("prior(tool,source)", prior), ("tfidf-LR", p_lr)):
        pt = p[te]
        res[name] = {"auc": float(roc_auc_score(yt, pt)), "recall@10%": float(recall_at(yt, pt)),
                     "ci_by_call": [float(v) for v in boot_ci(lambda i: recall_at(yt[i], pt[i]), len(yt))],
                     "ci_by_session": cluster_ci(pt)}
    (work / "toolfail_report.json").write_text(json.dumps(res, indent=1))
    return res
