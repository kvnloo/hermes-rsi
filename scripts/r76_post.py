"""r76 post hoc (labelled): uncapped B, fallback-job count, unbucketed pairs. Same population as r76_run.py."""
import sqlite3, collections, json
CUT = 1796008728.575351
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
rows = db.execute("select title, started_at, coalesce(ended_at,last_activity_at), cache_write_tokens, api_call_count, system_prompt_hash, model from sessions where source='cron' and title is not null and cache_write_tokens>0 and started_at<=?", (CUT,)).fetchall()
jobs = collections.defaultdict(list)
for t, s, e, cw, n, h, m in rows:
    jobs[t.split(" · ")[0]].append((s, e, cw, n, h, m))
tot = sum(r[3] for r in rows)
fallback = sum(1 for rs in jobs.values() if not [r for r in rs if (r[3] or 0) <= 2])
unb = 0; Bun = 0; nB = 0
for rs in jobs.values():
    rs.sort(key=lambda r: r[0])
    for a, b in zip(rs, rs[1:]):
        if a[1] is None or a[5] != b[5]: continue
        g = b[0] - a[1]
        if g < 0: continue
        same = a[4] is not None and a[4] == b[4]
        if g <= 3600 and not same: Bun += b[2]; nB += 1
        if g > 3600 and not same: unb += 1
out = {"n_runs": len(rows), "total_cw": tot, "jobs": len(jobs), "fallback_jobs": fallback, "B_pairs": nB,
       "B_uncapped_tokens": Bun, "B_uncapped_share_cw": Bun / tot, "hash_differs_gap_gt3600_pairs": unb}
print(json.dumps(out, indent=1))
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/results/r76_post.json", "w"), indent=1)
