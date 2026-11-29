"""r34 post hoc 2 (NOT prereg): split S&D by D finish_reason, injected-row prefix, preceding empty row. Read-only."""
import sqlite3, json, datetime, collections
HOME = "/Users/kvn/.hermes/profiles/"
SRC = ("gui", "tui", "local", "acp", "api_server", "desktop")
T0 = datetime.datetime(2026, 11, 20, tzinfo=datetime.timezone.utc).timestamp()
cells = collections.defaultdict(lambda: [0, 0, 0])  # n SD, n SDQ, n ping
inj = collections.Counter(); neg = 0
for prof in ("tek", "poteto", "pc"):
    db = sqlite3.connect(f"file:{HOME}{prof}/state.db?mode=ro", uri=True)
    for (sid,) in list(db.execute(f"select id from sessions where started_at>=? and source in ({','.join('?'*len(SRC))})", (T0,) + SRC)):
        rows = list(db.execute("select id,role,content,tool_calls,timestamp,finish_reason from messages where session_id=? order by id", (sid,)))
        for i, (mid, role, c, tc, ts, fr) in enumerate(rows):
            if role != "user" or i == 0 or rows[i-1][1] not in ("assistant", "tool"):
                continue
            if ts < rows[i-1][4] - 1:
                neg += 1
            if not (-1 <= ts - rows[i-1][4] <= 10):
                continue
            injected = (c or "").lstrip().startswith("[")
            prev_empty = rows[i-1][1] == "assistant" and not (rows[i-1][2] or "").strip() and not rows[i-1][3]
            d = next((r for r in rows[i+1:] if r[1] == "assistant"), None)
            inj["S", injected] += 1
            if d is None or d[3]:
                continue
            nxt = next((r for r in rows[i+1:] if r[1] == "user" and r[0] > d[0]), None)
            gap = (nxt[4] - d[4]) if nxt else None
            q = nxt is None or gap >= 120
            ping = nxt is not None and gap >= 120 and len((nxt[2] or "").strip()) <= 20
            k = (f"inj={injected}", f"prev_empty={prev_empty}", f"D_fr={d[5] or 'empty'}")
            cells[k][0] += 1; cells[k][1] += q; cells[k][2] += ping
            inj["SD", injected] += 1; inj["SDQ", injected] += q
out = dict(neg_ts_rows_dropped=neg, inj={f"{a}|{b}": v for (a, b), v in inj.items()},
           cells={" ".join(k): dict(SD=v[0], SDQ=v[1], ping=v[2]) for k, v in sorted(cells.items())})
print(json.dumps(out, indent=1))
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r34_post2.json", "w"), indent=1)
