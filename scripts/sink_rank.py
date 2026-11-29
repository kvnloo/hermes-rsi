"""Round 4 orientation: concentration of notional cost in long sessions (read-only state.db)."""
import sqlite3, json

OUT = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r4_orient.json"
out = {}
for prof in ("tek", "poteto", "pc"):
    db = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{prof}/state.db?mode=ro", uri=True)
    t0 = db.execute("select max(started_at) from sessions").fetchone()[0] - 7 * 86400
    rows = db.execute(
        "select source,model,coalesce(estimated_cost_usd,0),coalesce(api_call_count,0),"
        "coalesce(cache_read_tokens,0),parent_session_id is not null "
        "from sessions where started_at>=? and api_call_count>0", (t0,)).fetchall()
    tot = sum(r[2] for r in rows)
    by = {}
    for s, m, c, a, cr, ch in rows:
        k = f"{s}|{(m or '?').split('/')[-1][:28]}|{'child' if ch else 'top'}"
        d = by.setdefault(k, [0, 0, 0])
        d[0] += c; d[1] += 1; d[2] += a
    rs = sorted(rows, key=lambda r: -r[3])
    n = len(rs)

    def share(frac, idx):
        k = max(1, int(n * frac))
        return sum(r[idx] for r in rs[:k]) / max(1e-9, sum(r[idx] for r in rs))

    big = {th: (round(sum(r[2] for r in rows if r[3] >= th) / max(tot, 1e-9), 3),
                sum(1 for r in rows if r[3] >= th)) for th in (50, 100, 200, 400)}
    ex = sum(r[2] * (1 - 100 / r[3]) for r in rows if r[3] > 100) / max(tot, 1e-9)
    out[prof] = dict(n=n, total_usd=round(tot, 1), top5pct_by_calls_cost_share=round(share(.05, 2), 3),
                     top1pct_by_calls_cost_share=round(share(.01, 2), 3), cost_share_by_min_calls=big,
                     excess_beyond_100_calls_frac=round(ex, 3),
                     groups=[(k, round(v[0], 1), v[1], v[2]) for k, v in sorted(by.items(), key=lambda kv: -kv[1][0])[:8]])
print(json.dumps(out, indent=1))
json.dump(out, open(OUT, "w"), indent=1)
