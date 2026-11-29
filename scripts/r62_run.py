import gzip, json, sys
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from pathlib import Path
import numpy as np
from scipy.stats import rankdata
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from rsi_sidecar import toolfail as T

W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
sp = json.load(open(W / "toolfail_split.json"))
rd = lambda p: [json.loads(l) for l in gzip.open(p, "rt")]
allr = rd(W / "toolfail_rows.jsonl.gz")
tr = [r for r in allr if r["ts"] <= sp["until"] and r["started"] < sp["cutoff"]]
te = [r for r in allr if r["ts"] <= sp["until"] and r["started"] >= sp["cutoff"]]
sec = rd(W / "r23_rows.jsonl.gz") + rd(W / "r60_rows.jsonl.gz")
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
X = vec.fit_transform([T.text(r) for r in tr])
anyc = np.array([r["cls"] is not None for r in tr])
tt = np.array([r["cls"] == "tool_timeout" for r in tr])
mk = lambda y: LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, y)
m_pool, m_ovr = mk(anyc), mk(tt)


def first(rows):
    seen, k = set(), np.zeros(len(rows), bool)
    for i, r in enumerate(rows):
        if r["cls"]:
            key = (r["profile"], r["sid"], r["cls"])
            k[i] = key not in seen
            seen.add(key)
    return k


pct = lambda s: rankdata(s) / len(s)


def evalset(name, rows):
    f = first(rows)
    keep = f | np.array([r["cls"] is None for r in rows])
    rr = [r for r, k in zip(rows, keep) if k]
    Xr = vec.transform([T.text(r) for r in rr])
    pp, po = m_pool.predict_proba(Xr)[:, 1], m_ovr.predict_proba(Xr)[:, 1]
    arms = {"base": pp, "variant": np.maximum(pct(pp), pct(po))}
    k = int(0.10 * len(rr))
    cls = np.array([r["cls"] or "" for r in rr])
    pos = cls != ""
    sess = np.array([r["profile"] + r["sid"] for r in rr])
    fire = {}
    for a, s in arms.items():
        # tie-safe top-k
        order = np.lexsort((np.arange(len(s)), -s))[:k]
        f_ = np.zeros(len(rr), bool)
        f_[order] = True
        fire[a] = f_

    def rec(f_, m):
        return float(f_[m].mean()) if m.sum() else float("nan")

    out = {"rows": len(rr), "k": k}
    for label, m in [("tool_timeout", cls == "tool_timeout"), ("approval_timeout", cls == "approval_timeout"), ("pooled", pos)]:
        out[label] = {"n": int(m.sum()), "base": rec(fire["base"], m), "variant": rec(fire["variant"], m)}
    out["false_share"] = {a: float(1 - pos[fire[a]].mean()) for a in fire}
    out["per_class"] = {c: {"n": int((cls == c).sum()), "base": rec(fire["base"], cls == c), "variant": rec(fire["variant"], cls == c)}
                        for c in sorted(set(cls) - {""})}
    # paired session-cluster bootstrap
    us = np.unique(sess)
    members = {s: np.where(sess == s)[0] for s in us}
    rng = np.random.default_rng(1)
    d = {"tool_timeout": [], "approval_timeout": [], "pooled": []}
    ms = {"tool_timeout": cls == "tool_timeout", "approval_timeout": cls == "approval_timeout", "pooled": pos}
    for _ in range(500):
        idx = np.concatenate([members[s] for s in us[rng.integers(0, len(us), len(us))]])
        for l, m in ms.items():
            mm = m[idx]
            if mm.sum():
                d[l].append(float(fire["variant"][idx][mm].mean() - fire["base"][idx][mm].mean()))
    for l in d:
        out[l]["delta"] = out[l]["variant"] - out[l]["base"]
        out[l]["delta_ci"] = [float(np.percentile(d[l], 2.5)), float(np.percentile(d[l], 97.5))]
    return out


res = {"test_split": evalset("test", te), "r23_r60_pooled": evalset("sec", sec)}
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r62_out.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
