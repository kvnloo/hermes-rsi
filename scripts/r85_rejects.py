"""r85 follow-up, POST HOC (written after r85_audit showed 55 test-word terminal calls after the last counted call, 0 anchored).
Shows why the r82 matcher rejects them. Prints truncated command text to stdout only; saves counts only. Read-only."""
import collections, json, re
from pathlib import Path

here = Path(__file__).resolve().parent
src = (here / "r82_run.py").read_text()
g = {"__name__": "r82_matcher"}
exec(compile(src.split("\nrows = []\n")[0], "r82_run.py[matcher]", "exec"), g)
db, calls, RX, ANCH, head = g["db"], g["calls"], g["RX"], g["ANCH"], g["head"]
last = max(v[1] for v in calls.values())
# a test runner in command position: start of a line or after ; && || | ( , with optional wrappers
POS = re.compile(r"(?:^|[;&|(\n]|\bthen\b|\bdo\b)\s*(?:(?:[A-Za-z_]\w*=\S*|timeout\s+\S+|time|env|nice|uv run|poetry run)\s+)*"
                 r"(?:(?:\S*/)?python[\d.]*\s+-m\s+|(?:\S*/)?)(pytest|unittest|vitest|jest|npm (?:run )?test|pnpm (?:run )?test|yarn test|go test|cargo test|make test|npx (?:vitest|jest))(?=\s|$|[;&|)])")
c = collections.Counter()
for sid, ts, tc in db.execute("select session_id,timestamp,tool_calls from messages where role='assistant' and tool_calls is not null and timestamp>? order by timestamp", (last,)):
    for x in json.loads(tc):
        f = x.get("function", {})
        if f.get("name") != "terminal":
            continue
        cmd = json.loads(f.get("arguments") or "{}").get("command") or ""
        if not RX.search(cmd):
            continue
        assert not ANCH.match(head(cmd))
        m = POS.search(cmd)
        c["test_word"] += 1
        if m:
            c["runner_in_command_position"] += 1
            c["sessions:" + sid] += 1
            i = m.start()
            print("POS |", repr(cmd[:70]), "...", repr(cmd[max(0, i - 20):i + 90]))
        else:
            i = RX.search(cmd).start()
            print("no  |", repr(cmd[max(0, i - 50):i + 40]))
out = {"test_word": c["test_word"], "runner_in_command_position": c["runner_in_command_position"],
       "sessions_with_position_match": sum(1 for k in c if k.startswith("sessions:"))}
(here.parent / "results" / "r85_rejects.json").write_text(json.dumps(out))
print(out)
