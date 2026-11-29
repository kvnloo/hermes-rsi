"""r34: ping-free steer-drop signature. Prereg r34_prereg.md (fc7db4b). Read-only."""
import sqlite3, json, datetime
HOME = "/Users/kvn/.hermes/profiles/"
SRC = ("gui", "tui", "local", "acp", "api_server", "desktop")
T0 = datetime.datetime(2026, 11, 20, tzinfo=datetime.timezone.utc).timestamp()
ev = []; nS = 0; nSD = 0; nuser = 0; ctrl = None
for prof in ("tek", "poteto", "pc"):
    db = sqlite3.connect(f"file:{HOME}{prof}/state.db?mode=ro", uri=True)
    sids = [r[0] for r in db.execute(
        f"select id from sessions where started_at>=? and source in ({','.join('?'*len(SRC))})", (T0,) + SRC)]
    for sid in sids:
        rows = list(db.execute("select id,role,content,tool_calls,timestamp from messages where session_id=? order by id", (sid,)))
        for i, (mid, role, c, tc, ts) in enumerate(rows):
            if role != "user":
                continue
            nuser += 1
            if i == 0 or rows[i-1][1] not in ("assistant", "tool") or ts - rows[i-1][4] > 10 or ts < rows[i-1][4] - 1:
                continue
            nS += 1
            d = next((r for r in rows[i+1:] if r[1] == "assistant"), None)
            if d is None or d[3]:
                continue
            nSD += 1
            nxt = next((r for r in rows[i+1:] if r[1] == "user" and r[0] > d[0]), None)
            gap = (nxt[4] - d[4]) if nxt else None
            if nxt is not None and gap < 120:
                continue
            e = dict(prof=prof, sid=sid, mid=mid, gap=gap, ping=bool(nxt and len((nxt[2] or "").strip()) <= 20), ts=ts)
            ev.append(e)
            if mid == 302283:
                ctrl = e
gaps = [e["gap"] for e in ev if e["gap"] is not None]
out = dict(users=nuser, S=nS, SD=nSD, SDQ=len(ev), no_next_user=sum(1 for e in ev if e["gap"] is None),
           gap_hours=sum(gaps) / 3600, ping_share=sum(e["ping"] for e in ev) / len(ev) if ev else None,
           pings=sum(e["ping"] for e in ev), ping_gap_hours=sum(e["gap"] for e in ev if e["ping"]) / 3600,
           G1_control=ctrl, G2=len(ev) >= 20,
           by_prof={p: sum(1 for e in ev if e["prof"] == p) for p in ("tek", "poteto", "pc")},
           sessions=len({e["sid"] for e in ev}))
json.dump(dict(out=out, events=ev), open("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r34_out.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
