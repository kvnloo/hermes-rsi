"""r85: why 834 anchored tool rows but 811 distinct (session, call id) keys. Read-only; counts only."""
import collections, json
from pathlib import Path

here = Path(__file__).resolve().parent
src = (here / "r82_run.py").read_text()
g = {"__name__": "r82_matcher"}
exec(compile(src.split("\nrows = []\n")[0], "r82_run.py[matcher]", "exec"), g)
db, calls = g["db"], g["calls"]
last = max(v[1] for v in calls.values())
by = collections.defaultdict(list)
for sid, cid, content, ts in db.execute("select session_id,tool_call_id,content,timestamp from messages where role='tool' and tool_name='terminal'"):
    if (sid, cid) in calls and calls[(sid, cid)][1] <= last:
        by[(sid, cid)].append((content, ts))
multi = {k: v for k, v in by.items() if len(v) > 1}
asst = collections.Counter()
for sid, tc in db.execute("select session_id,tool_calls from messages where role='assistant' and tool_calls is not null"):
    for c in json.loads(tc) or []:
        if (sid, c.get("id")) in multi:
            asst[(sid, c.get("id"))] += 1
out = {"keys": len(by), "rows": sum(map(len, by.values())), "multi_row_keys": len(multi),
       "extra_rows": sum(len(v) - 1 for v in multi.values()),
       "multi_keys_identical_content": sum(len({c for c, _ in v}) == 1 for v in multi.values()),
       "multi_keys_with_repeated_assistant_call": sum(asst[k] > 1 for k in multi)}
(here.parent / "results" / "r85_dups.json").write_text(json.dumps(out))
print(out)
