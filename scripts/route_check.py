"""Round 3 follow-up checks: proxy components, parent clustering, window restricted to first Sonnet subagent. Read-only."""
import sqlite3, sys, re, collections, datetime

con = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
T0 = datetime.datetime(2026, 11, 22, tzinfo=datetime.timezone.utc).timestamp()
FAIL = re.compile(r"(i was unable|could not complete|failed to|cannot proceed|blocked|error:)", re.I)
rows = con.execute("""select c.id,p.source,p.id,p.title,c.model,c.started_at,c.end_reason from sessions c
 join sessions p on p.id=c.parent_session_id where c.source='subagent' and c.started_at>=?
 and c.model in ('claude-opus-5-5','claude-sonnet-5-5') and c.end_reason is not null""", (T0,)).fetchall()
first_s = min(r[5] for r in rows if "sonnet" in r[4])
print("first sonnet subagent", datetime.datetime.fromtimestamp(first_s, datetime.timezone.utc))
stat = collections.defaultdict(collections.Counter)
par = collections.defaultdict(set)
ex = collections.defaultdict(list)
for sid, ps, pid, ptitle, m, st, er in rows:
    if ps not in ("cron", "gui") or st < first_s:
        continue
    arm = (ps, "sonnet" if "sonnet" in m else "opus")
    last = con.execute("select content from messages where session_id=? and role='assistant' and content is not null "
                       "and content!='' order by id desc limit 1", (sid,)).fetchone()
    t = (last[0] if last else "") or ""
    c = stat[arm]
    c["n"] += 1
    par[arm].add(pid if ps == "gui" else (ptitle or "").split(" ·")[0])
    e1, e2, e3 = er != "agent_close", len(t.strip()) < 40, bool(FAIL.search(t[-600:]))
    c["endbad"] += e1
    c["short"] += e2
    c["regex"] += e3
    c["any"] += (e1 or e2 or e3)
    if e3 and not e1 and not e2 and len(ex[arm]) < 5:
        ex[arm].append(FAIL.search(t[-600:]).group(0) + " :: " + t[-160:].replace("\n", " "))
for arm in sorted(stat):
    print(arm, dict(stat[arm]), "distinct parents/jobs:", len(par[arm]))
    for x in ex[arm]:
        print("   FLAG", x)
