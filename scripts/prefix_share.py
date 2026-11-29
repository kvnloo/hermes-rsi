"""Round 4: upper bound on the fixed-prefix share of input-side tokens (read-only tek state.db).

Every session's input-side/calls is >= its own per-call prefix, so U = min (and p5) of that ratio over a
group's EARLY-half sessions bounds the prefix from above; U*calls/input-side on the LATE half bounds the share.
Estimator B (calls + calls^2 OLS) was discarded after advisor review (collinear), so it is not computed.
"""
import sqlite3, json
import numpy as np

OUT = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r4_prefix_share.json"
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
t0 = db.execute("select max(started_at) from sessions").fetchone()[0] - 7 * 86400
rows = db.execute(
    "select s.source, s.api_call_count, coalesce(s.input_tokens,0)+coalesce(s.cache_read_tokens,0)+coalesce(s.cache_write_tokens,0),"
    "s.started_at, coalesce(length(p.prompt),0)/4.0, coalesce(s.tool_names,''), "
    "s.compression_fallback_streak+s.compression_ineffective_count+s.compression_overload_streak "
    "from sessions s left join system_prompts p on p.hash=s.system_prompt_hash "
    "where s.started_at>=? and s.api_call_count>0 and s.model='claude-opus-5-5'", (t0,)).fetchall()
n_all = len(rows)
rows = [r for r in rows if r[6] == 0]
med = float(np.median([r[3] for r in rows]))
early = [r for r in rows if r[3] < med]
late = [r for r in rows if r[3] >= med]
tot_late = sum(r[2] for r in late)
res = {"n_all": n_all, "n_after_compression_filter": len(rows), "n_early": len(early), "n_late": len(late),
       "late_input_side_tokens": tot_late, "groups": {}}
cov = 0.0
wsum = {"min": 0.0, "p5": 0.0}
for src in sorted({r[0] for r in rows}):
    E = [r for r in early if r[0] == src]
    L = [r for r in late if r[0] == src]
    yl = np.array([r[2] for r in L], float)
    cl = np.array([r[1] for r in L], float)
    g = dict(n_early=len(E), n_late=len(L), late_input_side_tokens=float(yl.sum()), late_token_frac=float(yl.sum() / tot_late))
    if len(E) >= 20 and len(L) >= 20:
        ratios = np.array([r[2] / r[1] for r in E], float)
        for name, U in (("min", float(ratios.min())), ("p5", float(np.percentile(ratios, 5)))):
            g["U_" + name] = U
            g["share_ub_" + name] = float(min(1.0, (U * cl / 1.0).sum() / yl.sum()))
        g["sysprompt_tokens_median"] = float(np.median([r[4] for r in E if r[4] > 0] or [0]))
        g["mean_input_per_call_late"] = float(yl.sum() / cl.sum())
        cov += yl.sum()
        for k in wsum:
            wsum[k] += g["share_ub_" + k] * yl.sum()
    else:
        g["share_ub_min"] = g["share_ub_p5"] = None
    res["groups"][src] = g
res["measured_token_coverage"] = cov / tot_late
res["overall_ub_min_over_measured"] = wsum["min"] / cov
res["overall_ub_p5_over_measured"] = wsum["p5"] / cov
print(json.dumps(res, indent=1))
json.dump(res, open(OUT, "w"), indent=1)
