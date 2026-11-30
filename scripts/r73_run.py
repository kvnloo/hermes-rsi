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
rd = lambda p: [json.loads(l) for l in gzip.open(p, "rt")]
assert hashlib.sha256((W / "r60_rows.jsonl.gz").read_bytes()).hexdigest()[:16] == "90e4461241eb8f4b"
allr = rd(W / "toolfail_rows.jsonl.gz")
tr = [r for r in allr if r["ts"] <= sp["until"] and r["started"] < sp["cutoff"]]
te = [r for r in allr if r["ts"] <= sp["until"] and r["started"] >= sp["cutoff"]]
r60 = rd(W / "r60_rows.jsonl.gz")
r23 = rd(W / "r23_rows.jsonl.gz")
ytr = np.array([r["cls"] is not None for r in tr])
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
X = vec.fit_transform([T.text(r) for r in tr])
clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, ytr)


def score(rows):
    return clf.predict_proba(vec.transform([T.text(r) for r in rows]))[:, 1]


cnt = collections.defaultdict(lambda: [0, 0])
for r, yy in zip(tr, ytr):
    c = cnt[(r["tool"], r["source"])]
    c[0] += int(yy)
    c[1] += 1
g = ytr.mean()


def prior(rows):
    return np.array([(cnt[(r["tool"], r["source"])][0] + 5 * g) / (cnt[(r["tool"], r["source"])][1] + 5) for r in rows])


def first(rows):
    seen, k = set(), np.zeros(len(rows), bool)
    for i, r in enumerate(rows):
        if r["cls"]:
            key = (r["profile"], r["sid"], r["cls"])
            k[i] = key not in seen
            seen.add(key)
    return k


SLOW = {"tool_timeout", "approval_timeout"}
f60 = first(r60)
keep = f60 | np.array([r["cls"] is None for r in r60])
rr = [r for r, k in zip(r60, keep) if k]
yy = np.array([r["cls"] is not None for r in rr])
rep = float(recall_at(yy, score(rr)))
print("repro recall@10 r60", rep, flush=True)
assert abs(rep - 0.772) <= 0.005, rep
pte = score(te)
cut = float(np.quantile(pte, 0.90))
prte = prior(te)
pcut = float(np.quantile(prte, 0.90))
res = {"repro_r60_recall10": rep, "test_calls": len(te), "cut": cut, "prior_cut": pcut,
       "test_fire_rate": float((pte >= cut).mean()), "prior_test_fire_rate": float((prte >= pcut).mean())}


def evalwin(name, rows):
    p = score(rows)
    pr = prior(rows)
    yf = first(rows)
    y = np.array([r["cls"] is not None for r in rows])
    fire = p >= cut
    pfire = pr >= pcut
    sess = np.array([f"{r['profile']}/{r['sid']}" for r in rows])
    members = [np.where(sess == s)[0] for s in np.unique(sess)]
    rng = np.random.default_rng(1)
    o = []
    for _ in range(500):
        idx = np.concatenate([members[j] for j in rng.integers(0, len(members), len(members))])
        o.append(float(fire[idx].mean()))
    k = int(fire.sum())
    order = np.argsort(-(pr + np.random.default_rng(0).random(len(pr)) * 1e-9))[:k]
    pk = np.zeros(len(rows), bool)
    pk[order] = True
    slow = np.array([r["cls"] in SLOW for r in rows]) & yf
    res[name] = {
        "calls": len(rows), "sessions": len(members), "first_pos": int(yf.sum()),
        "fire_rate": float(fire.mean()), "fire_ci": [float(np.percentile(o, 2.5)), float(np.percentile(o, 97.5))],
        "recall_at_cut": float(fire[yf].mean()), "hits": int(fire[yf].sum()),
        "false_nudge_share_allcalls": float(1 - (fire & y).sum() / max(1, fire.sum())),
        "slow_pos": int(slow.sum()), "slow_recall": float(fire[slow].mean()) if slow.sum() else None,
        "prior_fire_rate": float(pfire.mean()), "prior_recall_at_own_cut": float(pfire[yf].mean()),
        "prior_recall_at_lr_rate": float(pk[yf].mean()),
        "prior_slow_recall_own_cut": float(pfire[slow].mean()) if slow.sum() else None,
        "prior_slow_recall_lr_rate": float(pk[slow].mean()) if slow.sum() else None}



evalwin("r60_primary", r60)
assert abs(res["r60_primary"]["recall_at_cut"] - 0.685) < 0.002 and res["r60_primary"]["hits"] == 213 and abs(res["r60_primary"]["fire_rate"] - 0.0718) < 0.0005, res["r60_primary"]
assert abs(cut - 0.33588) < 1e-4, cut
print("preflight ok", flush=True)
import hashlib as H
out = W / "r73_rows.jsonl.gz"
r60max = max(r["started"] for r in r60)
if not out.exists():
    fr = []
    for p in ("tek", "poteto", "pc"):
        fr += T.extract(str(Path.home() / ".hermes/profiles" / p / "state.db"), p)
    fr = sorted((r for r in fr if r["started"] > r60max and r["ts"] <= time.time() - 3600), key=lambda r: r["ts"])
    with gzip.open(out, "wt") as f:
        for r in fr:
            f.write(json.dumps(r) + "\n")
res["r73_sha"] = H.sha256(out.read_bytes()).hexdigest()[:16]
fresh = rd(out)
f = first(fresh)
nfp = int(f.sum())
print("fresh calls", len(fresh), "first-pos", nfp, flush=True)
if nfp >= 150:
    evalwin("r73_fresh", fresh)
    fire = score(fresh) >= cut
    cls = np.array([r["cls"] or "" for r in fresh])
    m = f & ~np.isin(cls, ["kevin_header", "timer_guard"])
    res["r73_seen_only"] = {"first_pos": int(m.sum()), "hits": int(fire[m].sum()), "recall": float(fire[m].mean())}
    res["r73_per_class"] = {c: {"n": int((f & (cls == c)).sum()), "recall": float(fire[f & (cls == c)].mean())} for c in sorted(set(cls) - {""})}
else:
    res["r73_fresh"] = {"gate": "FAIL <150", "first_pos": nfp}
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r73_out.json").write_text(json.dumps(res, indent=1))
print(json.dumps({k: v for k, v in res.items() if k != "r60_primary"}, indent=1))
