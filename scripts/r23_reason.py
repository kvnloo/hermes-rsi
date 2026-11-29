"""Round 23: reasoning share of tek Opus output. usage: r23_reason.py"""
import sqlite3, numpy as np
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
rows = db.execute("select source,started_at,input_tokens,cache_read_tokens,cache_write_tokens,output_tokens,reasoning_tokens,"
                  "coalesce(actual_cost_usd,estimated_cost_usd,0) from sessions "
                  "where started_at>=1795336911.9 and model='claude-opus-5-5' and api_call_count>0").fetchall()
src = np.array([r[0] for r in rows]); T = np.array([r[1] for r in rows]); med = np.median(T)
A = np.array([r[2:7] for r in rows], float); y = np.array([r[7] for r in rows], float)
out, rea = A[:, 3], A[:, 4]
ok = out > 0
print("n", len(rows), "subset gate", (rea[ok] <= out[ok]).mean())
c = np.linalg.lstsq(A / 1e6, y, rcond=None)[0]
print("OLS in,cr,cw,out,reason", np.round(c, 3))
P = np.array([4, .2, 8, 20.])
cost_out = out / 1e6 * 20
tot = (A[:, :4] / 1e6 * P).sum(1)
rng = np.random.default_rng(0)

def share(m, n=1000):
    idx = np.where(m)[0]
    s = rea[idx].sum() / out[idx].sum()
    b = []
    for _ in range(n):
        k = rng.choice(idx, len(idx))
        b.append(rea[k].sum() / out[k].sum())
    return s, np.percentile(b, [2.5, 97.5])

for half, m in [("early", T < med), ("late", T >= med)]:
    for s in ["ALL", "subagent", "gui", "cron", "kanban"]:
        mm = m & ((src == s) if s != "ALL" else np.ones(len(src), bool))
        if mm.sum() < 5:
            continue
        sh, ci = share(mm)
        osh = cost_out[mm].sum() / tot[mm].sum()
        print(half, s, "n", mm.sum(), "reason/out %.3f" % sh, np.round(ci, 3), "out cost share %.3f" % osh,
              "implied reason cost share %.3f" % (sh * osh))
