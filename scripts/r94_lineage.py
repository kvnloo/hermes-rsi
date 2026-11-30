"""r94: descriptive lineage check for the non-kanban fired decisions. Counts only; no message text is selected out.
Read only. data.db is read immutable (lower bound). Does not change wake (c), which is same-session (r84)."""
import sqlite3
import time

P = "file:/Users/kvn/.hermes/profiles/poteto/"
d = sqlite3.connect(P + "plugin-data/rsi/data.db?immutable=1", uri=True)
s = sqlite3.connect(P + "state.db?mode=ro", uri=True)
iso = lambda t: time.strftime("%FT%TZ", time.gmtime(t))
Q = ("select count(*), coalesce(sum(substr(content,1,1) is not '['),0) from messages "
     "where session_id=? and role='user' and timestamp>?")
for sid, ts, pf in d.execute("select session_id,ts,platform from decisions where fired and platform!='kanban' order by ts").fetchall():
    parent = s.execute("select parent_session_id from sessions where id=?", (sid,)).fetchone()[0]
    kids = [r[0] for r in s.execute(
        "with recursive t(id) as (select id from sessions where parent_session_id=? union "
        "select x.id from sessions x join t on x.parent_session_id=t.id) select id from t", (sid,))]
    up, seen = [], {sid}
    while parent and parent not in seen:
        seen.add(parent)
        up.append(parent)
        row = s.execute("select parent_session_id from sessions where id=?", (parent,)).fetchone()
        parent = row[0] if row else None
    line = [pf, iso(ts), "same(all,no-[)", s.execute(Q, (sid, ts)).fetchone()]
    for name, ids in (("descendants", kids), ("ancestors", up)):
        c = [s.execute(Q, (i, ts)).fetchone() for i in ids]
        line += [name, len(ids), "later user-role (all,no-[)", (sum(a for a, _ in c), sum(b for _, b in c))]
    print(*line)
