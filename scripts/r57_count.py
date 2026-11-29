import sqlite3, re, sys, json, collections
END = 1796005200.0  # 2026-11-29 22:20Z approx; recomputed below
import calendar, time
END = calendar.timegm(time.strptime("2026-11-29 22:40", "%Y-%m-%d %H:%M"))
out = {}
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    rows = c.execute("select session_id, tool_name, content from messages where role='tool' "
                     "and content like '%same_tool_failure%' and timestamp<=?", (END,)).fetchall()
    tot = collections.Counter(); sess = collections.defaultdict(set)
    sig = collections.defaultdict(lambda: [0, set()])
    for sid, tn, ct in rows:
        tot[tn] += 1; sess[tn].add(sid)
        head = ct.split("[Tool loop warning")[0]
        m = re.search(r'"error":\s*"([^"]{0,90})', head)
        s = m.group(1) if m else head.strip()[:60]
        s = re.sub(r"/[^ '\"]+", "<P>", s); s = re.sub(r"\d+", "N", s)
        k = (tn, s); sig[k][0] += 1; sig[k][1].add(sid)
    print(p, "events", len(rows), "sessions", len({r[0] for r in rows}))
    for tn, n in tot.most_common(): print("  ", tn, n, len(sess[tn]))
    for (tn, s), (n, ss) in sorted(sig.items(), key=lambda x: -x[1][0])[:8]:
        print("   SIG", tn, n, len(ss), repr(s))
