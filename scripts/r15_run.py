"""r15: Hermes detector vs LR on primary block classes. python -I r15_run.py <work> <out_json> [--gate]"""
import collections, datetime, json, sqlite3, sys
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
sys.path.insert(1, "/Users/kvn/.hermes/hermes-agent")
from rsi_sidecar import toolfail as T

PRIM = {"script_flag_block", "recursive_delete_block", "heredoc_block"}
work, out = Path(sys.argv[1]), Path(sys.argv[2])
gate_only = "--gate" in sys.argv
H = Path.home() / ".hermes/profiles"


def full_args(c):
    d = {}
    for tcs, in c.execute("select tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                f = tc.get("function", {})
                d[tc.get("id") or tc.get("call_id")] = f.get("arguments") or ""
        except Exception:
            pass
    return d


rows = []
for p in ("tek", "poteto", "pc"):
    db = str(H / p / "state.db")
    rs = T.extract(db, p)
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    fa = full_args(c)
    ids = [t for (t,) in c.execute("select tool_call_id from messages where role='tool' and tool_call_id is not null and active=1") if t in fa]
    assert len(ids) == len(rs), (p, len(ids), len(rs))  # same filter/order as T.extract (DB live: may drift)
    for r, i in zip(rs, ids):
        r["full"] = fa[i]
    rows += rs
sp = json.loads((work / "toolfail_split.json").read_text())
rows = [r for r in rows if r["ts"] <= sp["until"]]
rows.sort(key=lambda r: r["ts"])
cut = sp["cutoff"]
test = np.array([r["started"] >= cut for r in rows])
y = np.array([r["cls"] is not None for r in rows])
yp = np.array([r["cls"] in PRIM for r in rows])
ys = np.array([r["cls"] in PRIM or r["cls"] == "approval_timeout" for r in rows])
seen, keep = set(), np.ones(len(rows), bool)
for i, r in enumerate(rows):
    if r["cls"] and test[i]:
        k = (r["profile"], r["sid"], r["cls"])
        if k in seen:
            keep[i] = False
        seen.add(k)
tr, te = ~test, test & keep
print("rows", len(rows), "train", tr.sum(), "test", te.sum(), "primary pos train/test", yp[tr].sum(), yp[te].sum(),
      "secondary test", ys[te].sum())
print("primary test by class", collections.Counter(r["cls"] for r, t, k in zip(rows, test, keep) if t and k and r["cls"] in PRIM))
if gate_only or yp[te].sum() < 50:
    print("GATE", "FAIL" if yp[te].sum() < 50 else "PASS (gate-only run)")
    sys.exit(0)

from tools.approval_detection import detect_dangerous_command as det


def cmd(r):
    try:
        a = json.loads(r["full"])
        return a.get("command") if isinstance(a, dict) else None
    except Exception:
        return None


FAM = ("script execution via", "heredoc", "recursive delete")
def _det(c):
    try:
        res = det(c)
    except Exception:
        return False
    return bool(res[0] and res[1] and any(f in res[1] for f in FAM))


import multiprocessing as mp
import time
cmds = [cmd(r) for r in rows]
uniq = sorted({c for c in cmds if c})
print("unique commands", len(uniq), flush=True)
t0 = time.time()
with mp.Pool(8) as pool:
    flags = pool.map(_det, uniq, chunksize=40)
print("detector secs", round(time.time() - t0), flush=True)
fm = dict(zip(uniq, flags))
fire = np.array([bool(c) and fm[c] for c in cmds])
print("rule fires train/test", fire[tr].sum(), fire[te].sum())
sc = collections.defaultdict(lambda: [0, 0])
for r, f, y_, t in zip(rows, fire, yp, tr):
    if t and f:
        sc[r["source"]][0] += int(y_)
        sc[r["source"]][1] += 1
print("train source precision (prec, fires)", {s: (round(v[0] / v[1], 3), v[1]) for s, v in sc.items()})
okS = {s for s, v in sc.items() if v[0] / v[1] >= 0.25}
fire2 = np.array([f and r["source"] in okS for r, f in zip(rows, fire)])
print("rule+source fires test", fire2[te].sum(), "sources", sorted(okS))

txt = [T.text(r) for r in rows]
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
X = vec.fit_transform([t for t, m in zip(txt, tr) if m])
Xall = vec.transform(txt)
p_any = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, y[tr]).predict_proba(Xall)[:, 1]
p_pri = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, yp[tr]).predict_proba(Xall)[:, 1]
idx = np.where(te)[0]
o = np.argsort(-p_any[idx], kind="stable")[: int(len(idx) * .1)]
print("LR-any recall@10% (all classes):", y[idx][o].sum() / y[idx].sum())

keys = [(rows[i]["profile"], rows[i]["sid"]) for i in idx]
umap = {k: j for j, k in enumerate(dict.fromkeys(keys))}
g = np.array([umap[k] for k in keys])
G = g.max() + 1


def topn(p, n):
    m = np.zeros(len(idx), bool)
    m[np.argsort(-p[idx], kind="stable")[:n]] = True
    return m


def stats(m, l):
    n = int(m.sum())
    return {"n": n, "hits": int((m & l).sum()), "prec": float((m & l).sum() / max(n, 1)), "recall": float((m & l).sum() / max(l.sum(), 1))}


R = {"test": int(len(idx)), "pos_primary": int(yp[idx].sum()), "pos_secondary": int(ys[idx].sum())}
rng = np.random.default_rng(0)
for name, f in (("rule", fire), ("rule+source", fire2)):
    mr = f[idx]
    n = int(mr.sum())
    arms = {"rule": mr, "LR-any": topn(p_any, n), "LR-primary": topn(p_pri, n)}
    for lname, lab in (("primary", yp), ("secondary", ys)):
        l = lab[idx]
        res = {a: stats(m, l) for a, m in arms.items()}
        d = []
        for _ in range(2000):
            w = np.bincount(rng.integers(0, G, G), minlength=G)[g]
            a = ((arms["rule"] & l) * w).sum() / max((arms["rule"] * w).sum(), 1)
            b = ((arms["LR-primary"] & l) * w).sum() / max((arms["LR-primary"] * w).sum(), 1)
            d.append(a - b)
        res["diff_rule_minus_LRprimary_CI"] = [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]
        R[f"{name}|{lname}"] = res
        print(name, lname, json.dumps(res))
by = collections.defaultdict(lambda: [0, 0])
byd = collections.defaultdict(lambda: [0, 0])
for i in idx:
    if fire[i]:
        r = rows[i]
        day = datetime.datetime.fromtimestamp(r["ts"], datetime.timezone.utc).strftime("%m-%d")
        by[r["source"]][0] += int(yp[i]); by[r["source"]][1] += 1
        byd[day][0] += int(yp[i]); byd[day][1] += 1
R["rule_by_source_hits_fires"] = dict(by)
R["rule_by_day_hits_fires"] = dict(sorted(byd.items()))
print("rule by source (hits,fires)", dict(by))
print("rule by day", R["rule_by_day_hits_fires"])
print("rule fires on test by cls:", collections.Counter(rows[i]["cls"] for i in idx if fire[i]))
out.write_text(json.dumps(R, indent=1))
