import sqlite3, sys, datetime
db = sys.argv[1]
c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
print("sessions cols", [r[1] for r in c.execute("pragma table_info(sessions)")])
print("messages cols", [r[1] for r in c.execute("pragma table_info(messages)")])
print("ts range", c.execute("select min(started_at),max(started_at),typeof(started_at) from sessions").fetchone())
cut = datetime.datetime(2026, 11, 18, tzinfo=datetime.timezone.utc).timestamp()
print("source x (>=Nov18, top-level): source, n, costed")
for r in c.execute("select source,count(*),sum(estimated_cost_usd>0) from sessions where started_at>=? and parent_session_id is null group by 1", (cut,)):
    print(r)
print("sessions before cut:", c.execute("select count(*) from sessions where started_at<?", (cut,)).fetchone())
q = """select s.source,count(*) from messages m join sessions s on s.id=m.session_id
where s.started_at>=? and s.parent_session_id is null and m.role='user'
and exists(select 1 from messages n where n.session_id=m.session_id and n.role='user' and n.id>m.id)
group by 1"""
for r in c.execute(q, (cut,)):
    print("labelable (has later user msg)", r)
