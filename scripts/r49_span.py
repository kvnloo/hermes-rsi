import sqlite3, collections, statistics
B = [(60, '<1m'), (300, '1-5m'), (1800, '5-30m'), (7200, '30m-2h'), (1e18, '>2h')]
def bk(x):
    for t, n in B:
        if x < t:
            return n
for p in ('poteto', 'tek'):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    rows = c.execute("""select s.id,s.source,min(case when m.role='user' then m.timestamp end),
      max(case when m.role='assistant' then m.timestamp end),sum(m.role='user')
      from sessions s join messages m on m.session_id=s.id group by s.id""").fetchall()
    print('==', p, 'sessions', len(rows))
    bysrc = collections.defaultdict(list)
    for sid, src, a, b, nu in rows:
        if a and b and nu and nu >= 2:
            bysrc[src].append((b - a, nu))
    for name, grp in (('interactive', lambda s: s not in ('cron', 'kanban')), ('all', lambda s: True)):
        v = [x for s, l in bysrc.items() if grp(s) for x in l]
        cnt = collections.Counter(bk(d) for d, _ in v)
        print(name, 'n>=2user', len(v), dict(cnt),
              'max share', round(max(cnt.values()) / len(v), 3) if v else None,
              'median s', round(statistics.median(d for d, _ in v)) if v else None)
    print({s: len(l) for s, l in bysrc.items()})
