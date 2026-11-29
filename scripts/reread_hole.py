"""Round 6: split the skipped late-half hole (tokens) into compacted vs plain mismatch, and bound the P2 share needed to flip the verdict."""
import sqlite3, json
import numpy as np

T0, SPLIT = 1795336911.917302, 1795661752.168711
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
comp = set(r[0] for r in db.execute("select distinct session_id from messages where active=0"))
rows = db.execute("select id, coalesce(input_tokens,0)+coalesce(cache_read_tokens,0)+coalesce(cache_write_tokens,0) from sessions "
                  "where started_at>=? and api_call_count>0 and model='claude-opus-5-5'", (SPLIT,)).fetchall()
tot = sum(r[1] for r in rows)
late = json.load(open("/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r6_late.json"))
used_frac = 1 - late["skipped_token_share"]
hole = 1 - used_frac
p2 = late["all"]["p2"]
print("late total tokens", tot, "late sessions", len(rows), "compacted sessions", sum(1 for r in rows if r[0] in comp),
      "compacted token share of late", sum(r[1] for r in rows if r[0] in comp) / tot)
print("hole share", hole, "p2 used", p2, "needed hole p2 share for 0.10 overall", (0.10 - p2 * used_frac) / hole)
print("needed for CI upper", (0.10 - late["all"]["p2_ci"][1] * used_frac) / hole)
