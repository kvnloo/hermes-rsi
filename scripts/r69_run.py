import json
from pathlib import Path
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r62_run.py").read().split("def evalset")[0]
g = {}
exec(compile(src, "r62_head", "exec"), g)
np, T, first, vec, m_pool, te, sec = (g[k] for k in ["np", "T", "first", "vec", "m_pool", "te", "sec"])
import sqlite3
from pathlib import Path as P
RT = {}
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{P.home()}/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    for tcid, ts in c.execute("select tool_call_id, timestamp from messages where role='tool' and tool_call_id is not null and active=1"):
        RT[(p, tcid)] = ts
GRID = {"primary": None, "config": (0.168, 0.05, 0.02), "guards0.02": "g", "equal": (1, 1, 1)}


def run(rows):
    f = first(rows)
    rr = [r for r, k in zip(rows, f | np.array([r["cls"] is None for r in rows])) if k]
    pp = m_pool.predict_proba(vec.transform([T.text(r) for r in rr]))[:, 1]
    n = len(rr)
    k = int(0.10 * n)
    o = np.lexsort((np.arange(n), -pp))[:k]
    fire = np.zeros(n, bool)
    fire[o] = True
    cls = np.array([r["cls"] or "" for r in rr])
    pos = cls != ""
    sess = np.array([r["profile"] + r["sid"] for r in rr])
    byc = {c: [int((cls == c).sum()), int(fire[cls == c].sum())] for c in sorted(set(cls) - {""})}

    dur = np.array([max(0.0, (RT[(r["profile"], r["tcid"])] - r["ts"]) / 3600) if (r["profile"], r["tcid"]) in RT else 0.0 for r in rr])
    miss = int(sum(1 for r, c0 in zip(rr, cls) if c0 and (r["profile"], r["tcid"]) not in RT))

    def w(c, W, d=None):
        d = dur if d is None else d
        if W is None:
            return np.where(c == "", 0, d)
        if W == "g":
            return np.where(c == "", 0, np.where((c == "approval_timeout") | (c == "tool_timeout"), d, 0.02))
        return np.where(c == "approval_timeout", W[0], np.where(c == "tool_timeout", W[1], np.where(c == "", 0, W[2])))

    def diff(idx, W):
        c, fi = cls[idx], fire[idx]
        ww = w(c, W, dur[idx])
        p = c != ""
        return (ww[fi].sum() / ww.sum()) - fi[p].sum() / p.sum()

    us = np.unique(sess)
    mem = {s: np.where(sess == s)[0] for s in us}
    rng = np.random.default_rng(1)
    out = {"rows": n, "k": k, "count_recall": float(fire[pos].mean()), "by_class[n,hits]": byc, "missing_dur_pos": miss, "hours_total_primary": float(w(cls, None).sum()), "grid": {}}
    for name, W in GRID.items():
        d = [diff(np.concatenate([mem[s] for s in us[rng.integers(0, len(us), len(us))]]), W) for _ in range(500)]
        ww = w(cls, W)
        out["grid"][name] = {"weighted_recall": float(ww[fire].sum() / ww.sum()), "diff": float(diff(np.arange(n), W)),
                             "ci": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]}
    return out


res = {"test_split": run(te), "r23_r60": run(sec)}
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r69_out.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
