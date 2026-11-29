import json, os, sqlite3, collections, datetime
W = "/Volumes/sandbox/tek/rsi-lab/work/velocity/data.db"
S = os.path.expanduser("~/.hermes/profiles/poteto/state.db")
d = sqlite3.connect(f"file:{W}?mode=ro")
s = sqlite3.connect(f"file:{S}?mode=ro&immutable=1")
newest = s.execute("select max(timestamp) from messages").fetchone()[0]
print("newest", datetime.datetime.utcfromtimestamp(newest))
U = d.execute("select session_id, ts from decisions where n_changed>0 and evidence_present=0").fetchall()
print(len(U), "dates", collections.Counter(datetime.datetime.utcfromtimestamp(t).strftime("%m-%d") for _, t in U))
shapes = collections.Counter()
for sid, ts in U:
    lh = s.execute("select max(timestamp) from messages where session_id=? and role='user' and timestamp<=?", (sid, ts)).fetchone()[0] or 0
    for (tc,) in s.execute("select tool_calls from messages where session_id=? and role='assistant' and tool_calls is not null and timestamp>? and timestamp<=?", (sid, lh, ts)):
        for c in json.loads(tc or "[]"):
            f = c.get("function", {})
            if f.get("name") in ("patch", "write_file"):
                p = json.loads(f.get("arguments") or "{}").get("path", "")
                shapes["/".join(p.split("/")[:5])] += 1
print(shapes.most_common(15))
