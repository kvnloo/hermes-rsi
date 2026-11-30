"""r75 descriptive: cross-run cache reuse for tek cron jobs (state.db read-only).
PREREG (written before the run): job = title text before ' · '. Runs sorted by started_at per job.
gap = started_at - previous run's ended_at (fallback last_activity_at). Redundant UB per run =
min(cache_write, previous run's cache_write) when 0 <= gap <= 300 s. Metric = sum(redundant)/sum(cron cache_write).
Bar: >= 0.05 at 300 s -> KEEP (a cron-batching / cadence lever worth a proposal); else DROP. 3600 s reported as secondary.
Not harness.json baseline/variant."""
import sqlite3, json, collections
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
rows = db.execute("select title, started_at, coalesce(ended_at,last_activity_at), cache_write_tokens, cache_read_tokens from sessions where source='cron' and title is not null and cache_write_tokens>0").fetchall()
jobs = collections.defaultdict(list)
for t, s, e, cw, cr in rows:
    jobs[t.split(" · ")[0]].append((s, e, cw, cr))
tot = sum(r[3] for r in rows)
out = {"n_runs": len(rows), "n_jobs": len(jobs), "total_cache_write": tot}
for ttl in (300, 3600):
    red = 0; n = 0
    for j, rs in jobs.items():
        rs.sort()
        for a, b in zip(rs, rs[1:]):
            if a[1] is None: continue
            g = b[0] - a[1]
            if 0 <= g <= ttl:
                red += min(a[2], b[2]); n += 1
    out[f"ttl{ttl}"] = {"pairs": n, "redundant_ub": red, "share": red / tot}
print(json.dumps(out, indent=1))
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/results/r75_out.json", "w"), indent=1)
