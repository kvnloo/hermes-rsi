"""r34 post hoc (NOT prereg): specificity of the steer-drop signature vs all other user rows, same D&Q rule. Read-only."""
import sqlite3, json, datetime
HOME = "/Users/kvn/.hermes/profiles/"
SRC = ("gui", "tui", "local", "acp", "api_server", "desktop")
T0 = datetime.datetime(2026, 11, 20, tzinfo=datetime.timezone.utc).timestamp()
arms = {"steer": [], "other": []}
for prof in ("tek", "poteto", "pc"):
    db = sqlite3.connect(f"file:{HOME}{prof}/state.db?mode=ro", uri=True)
    for (sid,) in list(db.execute(f"select id from sessions where started_at>=? and source in ({','.join('?'*len(SRC))})", (T0,) + SRC)):
        rows = list(db.execute("select id,role,content,tool_calls,timestamp from messages where session_id=? order by id", (sid,)))
        for i, (mid, role, c, tc, ts) in enumerate(rows):
            if role != "user" or i == 0:
                continue
            steer = rows[i-1][1] in ("assistant", "tool") and -1 <= ts - rows[i-1][4] <= 10
            d = next((r for r in rows[i+1:] if r[1] == "assistant"), None)
            if d is None or d[3]:
                continue
            nxt = next((r for r in rows[i+1:] if r[1] == "user" and r[0] > d[0]), None)
            gap = (nxt[4] - d[4]) if nxt else None
            arms["steer" if steer else "other"].append((nxt is not None and gap >= 120 or nxt is None,
                                                         nxt is not None and gap >= 120 and len((nxt[2] or "").strip()) <= 20,
                                                         nxt is not None and gap is not None and 120 <= gap <= 1800))
out = {}
for k, v in arms.items():
    n = len(v)
    out[k] = dict(SD=n, SDQ=sum(x[0] for x in v), ping=sum(x[1] for x in v), ping_per_SD=sum(x[1] for x in v) / n if n else None,
                  gap_120_1800=sum(x[2] for x in v))
print(json.dumps(out, indent=1))
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r34_post.json", "w"), indent=1)
