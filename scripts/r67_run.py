import json, sqlite3
from pathlib import Path
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r62_run.py").read().split("def evalset")[0]
g = {}
exec(compile(src, "r62_head", "exec"), g)
np, T, first, vec, m_pool, te = (g[k] for k in ["np", "T", "first", "vec", "m_pool", "te"])

rows = te
f = first(rows)
rr = [r for r, k in zip(rows, f | np.array([r["cls"] is None for r in rows])) if k]
pp = m_pool.predict_proba(vec.transform([T.text(r) for r in rr]))[:, 1]
n = len(rr)
k = int(0.10 * n)
o = np.lexsort((np.arange(n), -pp))[:k]
fire = np.zeros(n, bool)
fire[o] = True
pos = np.array([r["cls"] is not None for r in rr])
count_recall = float(fire[pos].mean())

dbs = {}
def tail_chars(profile, sid, ts):
    if profile not in dbs:
        dbs[profile] = sqlite3.connect("file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro" % profile, uri=True)
    c = dbs[profile].execute(
        "select coalesce(sum(length(coalesce(content,''))+length(coalesce(tool_calls,''))+length(coalesce(reasoning,''))),0),count(*)"
        " from messages where session_id=? and timestamp>?", (sid, float(ts))).fetchone()
    return c

w = np.zeros(n)
miss = 0
for i, r in enumerate(rr):
    if pos[i]:
        c, m = tail_chars(r["profile"], r["sid"], r["ts"])
        w[i] = c
        miss += (m == 0)
sess = np.array([r["profile"] + r["sid"] for r in rr])


def diff(idx):
    p = pos[idx]
    ww = w[idx][p]
    fi = fire[idx][p]
    return (ww[fi].sum() / ww.sum()) - fi.mean()


us = np.unique(sess)
mem = {s: np.where(sess == s)[0] for s in us}
rng = np.random.default_rng(1)
d = [diff(np.concatenate([mem[s] for s in us[rng.integers(0, len(us), len(us))]])) for _ in range(500)]
out = {"rows": n, "k": k, "positives": int(pos.sum()), "no_tail_rows": int(miss), "count_recall": count_recall,
       "weighted_recall": float(w[pos & fire].sum() / w[pos].sum()), "diff": float(diff(np.arange(n))),
       "ci": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
       "median_w_hit": float(np.median(w[pos & fire])) if (pos & fire).any() else None,
       "median_w_miss": float(np.median(w[pos & ~fire]))}
Path("/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/results/r67_out.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
