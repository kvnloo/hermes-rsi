"""Round 17: implied prices + cost decomposition of tek Opus sessions. usage: r17_cost.py"""
import sqlite3, collections
import numpy as np

db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
rows = db.execute(
    "select source,started_at,input_tokens,cache_read_tokens,cache_write_tokens,output_tokens,reasoning_tokens,"
    "coalesce(actual_cost_usd,estimated_cost_usd,0),cost_status,api_call_count from sessions "
    "where started_at>=1795336911.9 and model='claude-opus-5-5' and api_call_count>0").fetchall()
A = np.array([[r[2], r[3], r[4], r[5], r[6]] for r in rows], float) / 1e6
y = np.array([r[7] for r in rows], float)
print(collections.Counter(r[8] for r in rows))
for cols, name in [([0, 1, 2, 3], "in,cr,cw,out"), ([0, 1, 2, 3, 4], "+reason")]:
    c = np.linalg.lstsq(A[:, cols], y, rcond=None)[0]
    r2 = 1 - ((y - A[:, cols] @ c) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    print(name, np.round(c, 3), "R2", round(r2, 4))

P = np.array([4.0, 0.2, 8.0, 20.0])
T = np.array([r[1] for r in rows]); med = np.median(T)
src = np.array([r[0] for r in rows]); calls = np.array([r[9] for r in rows], float)
comp = A[:, :4] * P
for half, m in [("early", T < med), ("late", T >= med)]:
    tot = comp[m].sum()
    print(half, "total $%.0f" % tot, "shares in/cr/cw/out", np.round(comp[m].sum(0) / tot, 3))
    for s in ["subagent", "gui", "cron", "kanban"]:
        mm = m & (src == s)
        c = comp[mm].sum(0)
        print("  ", s, "n", mm.sum(), "$%.0f" % c.sum(), np.round(c / c.sum(), 3),
              "cw per call tok %.0f" % (A[mm, 2].sum() * 1e6 / calls[mm].sum()),
              "cr per call %.0f" % (A[mm, 1].sum() * 1e6 / calls[mm].sum()))
# call-count strata among subagents
sub = src == "subagent"
for half, m in [("early", T < med), ("late", T >= med)]:
    mm = m & sub; tot = comp[mm].sum()
    for lo, hi in [(0, 5), (5, 15), (15, 40), (40, 1e9)]:
        k = mm & (calls > lo) & (calls <= hi)
        print(half, "subagent calls (%d,%d]" % (lo, hi), "n", k.sum(), "cost share %.3f" % (comp[k].sum() / tot),
              "cw share within %.3f" % (comp[k, 2].sum() / max(comp[k].sum(), 1e-9)))
