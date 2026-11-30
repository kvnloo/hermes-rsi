# r68 post hoc 2: tek no-timeout-arg tool_timeouts, tool name x period, share >=400 s
import sys, json, sqlite3, collections
from pathlib import Path
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
c = sqlite3.connect("file:" + str(Path.home()) + "/.hermes/profiles/tek/state.db?mode=ro", uri=True)
calls = {}
for ts, tcs in c.execute("select timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
    try:
        for tc in json.loads(tcs):
            f = tc.get("function") or {}
            a = f.get("arguments")
            try:
                a = json.loads(a) if isinstance(a, str) else (a or {})
            except Exception:
                a = {}
            calls[tc.get("id") or tc.get("call_id")] = (ts, f.get("name"), a.get("timeout") if isinstance(a, dict) else None)
    except Exception:
        pass
cut = c.execute("select max(timestamp) from messages where active=1").fetchone()[0] - 7 * 86400
tab = collections.defaultdict(lambda: [0, 0])
for tcid, ts2, content in c.execute("select tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1"):
    if tcid in calls and T.classify(content) == "tool_timeout" and calls[tcid][2] is None:
        ts, name, _ = calls[tcid]
        k = (name, "recent" if ts >= cut else "earlier")
        tab[k][0] += 1
        tab[k][1] += (ts2 - ts) >= 400
for k, v in sorted(tab.items()):
    print(k, "n", v[0], "ge400", v[1])
