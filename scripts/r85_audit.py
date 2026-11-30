"""r85 gate AUDIT (not a hypothesis test, not harness.json). Committed before run. Read-only.
Question: why have anchored calls/sessions stayed 834/329 (r80, r82-r84) while tek messages grew?
Reuses r82_run.py's matcher unchanged (exec of its source up to 'rows = []').
Discriminate: STALE/BROKEN READ (matching calls exist that are not counted) vs STARVED (no new matching calls).
Also reads the other wake conditions: data.db fired rows and columns, tek token_count non-NULL."""
import collections, datetime, json, sqlite3
from pathlib import Path

here = Path(__file__).resolve().parent
src = (here / "r82_run.py").read_text()
assert src.count("\nrows = []\n") == 1
g = {"__name__": "r82_matcher"}
exec(compile(src.split("\nrows = []\n")[0], "r82_run.py[matcher]", "exec"), g)
db, calls, RX, ANCH, head = g["db"], g["calls"], g["RX"], g["ANCH"], g["head"]


def iso(t):
    if t is None:
        return None
    return datetime.datetime.fromtimestamp(float(t), datetime.timezone.utc).isoformat(timespec="seconds")


paired, any_tool = {}, collections.defaultdict(set)
for sid, cid, name in db.execute("select session_id,tool_call_id,tool_name from messages where role='tool'"):
    k = (sid, cid)
    any_tool[k].add(name)
    if name == "terminal" and k in calls:
        paired[k] = paired.get(k, 0) + 1
rows_n = sum(paired.values())
unpaired = [k for k in calls if k not in paired]
last_counted = max(calls[k][1] for k in paired)

msg_max, msg_n = db.execute("select max(timestamp), count(*) from messages").fetchone()
msg_after, sess_after = db.execute(
    "select count(*), count(distinct session_id) from messages where timestamp>?", (last_counted,)).fetchone()

after = collections.Counter()
term_max = None
for sid, ts, tc in db.execute("select session_id,timestamp,tool_calls from messages where role='assistant' and tool_calls is not null"):
    try:
        lst = json.loads(tc)
    except Exception:
        after["unparsed_tool_calls_after"] += ts > last_counted
        continue
    for c in (lst if isinstance(lst, list) else []):
        f = c.get("function", {}) if isinstance(c, dict) else {}
        name = f.get("name")
        if name == "terminal":
            term_max = ts if term_max is None else max(term_max, ts)
        if ts <= last_counted:
            continue
        after["call:" + str(name)] += 1
        raw = f.get("arguments") or ""
        if RX.search(raw):
            after["rx_in_args:" + str(name)] += 1
        if name == "terminal":
            try:
                cmd = json.loads(raw or "{}").get("command") or ""
            except Exception:
                after["terminal_bad_args"] += 1
                continue
            if RX.search(cmd):
                after["terminal_rx"] += 1
                if ANCH.match(head(cmd)):
                    after["terminal_anchored"] += 1

token_nonnull = db.execute("select count(token_count) from messages").fetchone()[0]
d = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi/data.db?mode=ro&immutable=1", uri=True)
cols = [r[1] for r in d.execute("pragma table_info(decisions)")]
n_dec = d.execute("select count(*) from decisions").fetchone()[0]
arms = None
if "arm" in cols and "fired" in cols:
    arms = [list(r) for r in d.execute("select arm,fired,count(*) from decisions group by arm,fired")]

out = {
    "anchored_calls_matched": len(calls), "anchored_tool_rows": rows_n, "paired_calls": len(paired),
    "sessions": len({k[0] for k in paired}),
    "unpaired_calls": len(unpaired),
    "unpaired_with_nonterminal_tool_row": sum(1 for k in unpaired if k in any_tool),
    "unpaired_newer_than_last_counted": sum(1 for k in unpaired if calls[k][1] > last_counted),
    "last_counted_call_utc": iso(last_counted), "last_terminal_call_utc": iso(term_max),
    "last_message_utc": iso(msg_max), "messages": msg_n,
    "messages_after_last_counted": msg_after, "sessions_after_last_counted": sess_after,
    "after_last_counted": dict(after.most_common()),
    "token_count_nonnull": token_nonnull,
    "datadb": {"rows": n_dec, "cols": cols, "arm_fired": arms},
}
(here.parent / "results" / "r85_audit.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
