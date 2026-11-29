"""r20 post hoc (labelled post hoc): direct prefix size for late subagent >40-call sessions, compaction rate, call-count match."""
import sqlite3
import numpy as np
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
rows = db.execute("select id,source,started_at,input_tokens,cache_read_tokens,cache_write_tokens,api_call_count,system_prompt_hash from sessions "
                  "where model='claude-opus-5-5' and api_call_count>0").fetchall()
med = np.median([r[2] for r in rows])
# direct: total prompt per call for 1-2 call subagent sessions, early+late
for lo, hi in [(1, 1), (2, 8)]:
    v = [(r[3] + r[4] + r[5]) / r[6] for r in rows if r[1] == "subagent" and lo <= r[6] <= hi]
    cw1 = [r[5] / r[6] for r in rows if r[1] == "subagent" and lo <= r[6] <= hi]
    print("subagent calls %d-%d n=%d prompt/call median %.0f p25 %.0f p75 %.0f; cw/call median %.0f" % (
        lo, hi, len(v), np.median(v), np.percentile(v, 25), np.percentile(v, 75), np.median(cw1)))
late = [r for r in rows if r[1] == "subagent" and r[2] >= med and r[6] > 40]
comp = 0; ratios = []
for r in late:
    c, a, k = db.execute("select sum(compacted=1 or _compressed_summary=1), sum(role='assistant' and compacted=0), count(*) from messages where session_id=?", (r[0],)).fetchone()
    comp += (c or 0) > 0; ratios.append((a or 0) / r[6])
print("late >40-call subagent n=%d with compacted/summary msgs %d (%.2f); median msg-derived assistant calls / api_call_count %.2f" % (
    len(late), comp, comp / len(late), np.median(ratios)))
for P in (30e3, 42e3, 50e3, 93e3):
    s = sum(P * (r[6] - 1) for r in late) / sum(r[4] for r in late)
    print("prefix share of cache_read if P=%dk: %.3f" % (P / 1e3, s))
