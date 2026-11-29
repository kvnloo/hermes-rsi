"""Round 4: fixed-prefix share of input-side tokens (read-only tek state.db)."""
import sqlite3, json
import numpy as np

OUT = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r4_prefix_share.json"
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
t0 = db.execute("select max(started_at) from sessions").fetchone()[0] - 7 * 86400
rows = db.execute(
    "select s.source, s.api_call_count, coalesce(s.input_tokens,0)+coalesce(s.cache_read_tokens,0)+coalesce(s.cache_write_tokens,0),"
    "coalesce(s.estimated_cost_usd,0), s.started_at, coalesce(s.input_tokens,0), coalesce(s.cache_read_tokens,0),"
    "coalesce(length(p.prompt),0), s.compression_fallback_streak+s.compression_ineffective_count+s.compression_overload_streak "
    "from sessions s left join system_prompts p on p.hash=s.system_prompt_hash "
    "where s.started_at>=? and s.api_call_count>0 and s.model='claude-opus-5-5'", (t0,)).fetchall()
rows = [r for r in rows if r[8] == 0]
med = float(np.median([r[4] for r in rows]))
early = [r for r in rows if r[4] < med]
late = [r for r in rows if r[4] >= med]
res = {"n_total": len(rows), "n_early": len(early), "n_late": len(late), "groups": {}}
tot_in = tot_A = tot_B = 0.0
for src in sorted({r[0] for r in rows}):
    E = [r for r in early if r[0] == src]
    L = [r for r in late if r[0] == src]
    if len(E) < 20 or len(L) < 20:
        continue
    short = [r[2] / r[1] for r in E if r[1] <= 2]
    P = float(np.median(short)) if len(short) >= 10 else float("nan")
    c = np.array([r[1] for r in E], float)
    y = np.array([r[2] for r in E], float)
    X = np.c_[c, c ** 2]
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    a, b = float(coef[0]), float(coef[1])
    cl = np.array([r[1] for r in L], float)
    yl = np.array([r[2] for r in L], float)
    shA = float(np.nansum(np.minimum(P * cl, yl)) / yl.sum())
    shB = float(np.clip(a, 0, None) * cl.sum() / yl.sum())
    # in-sample prefix check: input_tokens only (non-cached) per 1-call session, system prompt chars/4
    sp = [r[7] / 4 for r in E if r[7] > 0]
    res["groups"][src] = dict(n_early=len(E), n_late=len(L), n_short=len(short), P_median_input_side_per_call=P,
                              sysprompt_chars_over4_median=float(np.median(sp)) if sp else None,
                              fit_a=a, fit_b=b, late_input_side_tokens=float(yl.sum()), late_cost=float(sum(r[3] for r in L)),
                              share_A=shA, share_B=shB, median_calls_late=float(np.median(cl)))
    tot_in += yl.sum(); tot_A += shA * yl.sum(); tot_B += shB * yl.sum()
res["overall_late_share_A"] = tot_A / tot_in
res["overall_late_share_B"] = tot_B / tot_in
# input_tokens vs cache_read sanity
res["input_vs_cache_read_ratio"] = float(sum(r[5] for r in rows) / max(1, sum(r[6] for r in rows)))
print(json.dumps(res, indent=1))
json.dump(res, open(OUT, "w"), indent=1)
