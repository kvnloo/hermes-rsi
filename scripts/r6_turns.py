"""Round 6 step 1: owner turns from tek/pc/poteto state.db (read-only). usage: python -I r6_turns.py <out.jsonl>
Human message = role user, display_kind empty. Turn = human msg + following non-human rows until next human msg (same session).
Adds ts of the next human message and steer flag (display_kind non-empty rows in the turn)."""
import json, sqlite3, sys

SRC = ("gui", "tui", "api_server", "local", "acp", "desktop")
out = open(sys.argv[1], "w")
n = 0
for prof in ("tek", "pc", "poteto"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{prof}/state.db?mode=ro", uri=True)
    tmax = c.execute("select max(timestamp) from messages").fetchone()[0]
    for sid, src, st in c.execute(f"select id, source, started_at from sessions where source in ({','.join('?' * len(SRC))})", SRC).fetchall():
        ms = c.execute("select role, content, tool_calls, display_kind, timestamp from messages where session_id=? and active=1 order by id", (sid,)).fetchall()
        humans = [i for i, m in enumerate(ms) if m[0] == "user" and not (m[3] or "")]
        for k, i in enumerate(humans):
            j = humans[k + 1] if k + 1 < len(humans) else len(ms)
            seg = ms[i + 1:j]
            tools = []
            for r, ct, tcs, dk, ts in seg:
                if r == "assistant" and tcs:
                    try:
                        tools += [x["function"]["name"] for x in json.loads(tcs)]
                    except Exception:
                        pass
            last = seg[-1] if seg else None
            clean = bool(last and last[0] == "assistant" and not last[2] and (last[1] or "").strip())
            nxt = ms[j][1] if j < len(ms) else None
            end = last[4] if last else ms[i][4]
            steer = any(m[3] == "steer" for m in seg if m[0] == "user")  # r6 v1 used any(m[3]) (also process_complete etc.): over-broad, 318 vs r5's 8%
            out.write(json.dumps(dict(prof=prof, sid=sid, src=src, idx=k, ask=(ms[i][1] or "")[:2000],
                                      reply=((last[1] or "")[:1500] if clean else ""), tools=tools, clean=clean,
                                      next=(nxt or "")[:2000] if nxt else None, end=end, tmax=tmax, steer=steer,
                                      started=st)) + "\n")
            n += 1
print(n)
