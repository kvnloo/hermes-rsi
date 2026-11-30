"""r76 descriptive: split r75's cron pairs by system_prompt_hash (tek state.db, mode=ro).
PREREG (written before the run). Population: source='cron', title not null, cache_write>0, started_at <= 1796008728
(r76 schema peek max), 1588 runs expected. job = title before ' · '. Pair = consecutive runs of a job (by started_at),
same model required, gap = b.start - a.end (fallback last_activity_at), 0<=gap.
A: same hash, gap<=3600. B: hash differs, gap<=3600. C: same hash, gap>3600 (any gap, reported only).
P_job = median cache_write of that job's runs with api_call_count<=2 (cold floor); fallback = job min cache_write.
Metric = sum over B pairs of min(P_job, b.cache_write) / total cron cache_write. Bar >=0.05 KEEP (write PROPOSALS entry:
stable-prefix ordering); else DROP and retire the cross-run thread. Also report A (cap at P_job, expected ~0 recoverable),
absolute tokens, share of tek prompt tokens (input+cache_read+cache_write over all tek sessions), and a 1-call hit-rate vs gap
(api_call_count==1, cache_read>0 = cross-run hit) as TTL evidence. Not harness.json baseline/variant."""
import sqlite3, json, collections, statistics
CUT = 1796008728
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
rows = db.execute("select title, started_at, coalesce(ended_at,last_activity_at), cache_write_tokens, cache_read_tokens, api_call_count, system_prompt_hash, model from sessions where source='cron' and title is not null and cache_write_tokens>0 and started_at<=?", (CUT,)).fetchall()
prompt_total = db.execute("select sum(coalesce(input_tokens,0)+coalesce(cache_read_tokens,0)+coalesce(cache_write_tokens,0)) from sessions where started_at<=?", (CUT,)).fetchone()[0]
jobs = collections.defaultdict(list)
for t, s, e, cw, cr, n, h, m in rows:
    jobs[t.split(" · ")[0]].append((s, e, cw, cr, n, h, m))
tot = sum(r[3] for r in rows)
P = {}
for j, rs in jobs.items():
    cold = [r[2] for r in rs if (r[4] or 0) <= 2]
    P[j] = statistics.median(cold) if cold else min(r[2] for r in rs)
B = A = C = 0; nB = nA = nC = nskip = 0
hit = collections.defaultdict(lambda: [0, 0])
for j, rs in jobs.items():
    rs.sort(key=lambda r: r[0])
    for a, b in zip(rs, rs[1:]):
        if a[1] is None or a[6] != b[6]: nskip += 1; continue
        g = b[0] - a[1]
        if g < 0: nskip += 1; continue
        same = a[5] is not None and a[5] == b[5]
        rec = min(P[j], b[2])
        if g <= 3600 and not same: B += rec; nB += 1
        elif g <= 3600: A += rec; nA += 1
        elif same: C += rec; nC += 1
        if b[4] == 1:
            bucket = min(int(g // 300), 14)
            hit[bucket][1] += 1; hit[bucket][0] += (b[3] or 0) > 0
out = {"n_runs": len(rows), "total_cache_write": tot, "tek_prompt_tokens": prompt_total, "pairs_skipped_model_or_gap": nskip,
       "B_hash_differs_le3600": {"pairs": nB, "tokens": B, "share_cw": B / tot, "share_prompt": B / prompt_total},
       "A_same_hash_le3600": {"pairs": nA, "tokens_cap": A, "share_cw": A / tot},
       "C_same_hash_gt3600": {"pairs": nC, "tokens_cap": C, "share_cw": C / tot},
       "onecall_hit_by_gap_300s_bucket": {k: v for k, v in sorted(hit.items())}}
print(json.dumps(out, indent=1))
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/results/r76_out.json", "w"), indent=1)
