import sqlite3, collections, statistics, re
INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
B = [(60, '<1m'), (300, '1-5m'), (1800, '5-30m'), (7200, '30m-2h'), (1e18, '>2h')]
bk = lambda x: next(n for t, n in B if x < t)
STRICT = ('gui', 'tui', 'desktop', 'local')
sess = {}  # (profile,sid) -> (src, [user ts clean], last asst ts, [user ts raw])
for p in ('poteto', 'tek'):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    src = dict(c.execute("select id,source from sessions"))
    d = {}
    for sid, role, ts, content in c.execute("select session_id,role,timestamp,content from messages order by timestamp"):
        e = d.setdefault(sid, {'raw': [], 'clean': [], 'seen': set(), 'asst': None})
        if role == 'user':
            e['raw'].append(ts)
            t = content if isinstance(content, str) else str(content)
            if INJ.match(t) or t in e['seen']:
                continue
            e['seen'].add(t); e['clean'].append(ts)
        elif role == 'assistant':
            e['asst'] = ts
    for sid, e in d.items():
        sess[(p, sid)] = (src.get(sid), e)

def report(name, filt, key):
    for prof in ('poteto', 'tek', 'pooled'):
        v = []
        for (p, sid), (s, e) in sess.items():
            if (prof != 'pooled' and p != prof) or not filt(s):
                continue
            u = e[key]
            if len(u) >= 2 and e['asst'] and e['asst'] >= u[0]:
                v.append(e['asst'] - u[0])
        cnt = collections.Counter(bk(x) for x in v)
        print(name, key, prof, 'n', len(v), dict(cnt),
              'max share', round(max(cnt.values()) / len(v), 3) if v else None,
              'median s', round(statistics.median(v)) if v else None)

for key in ('raw', 'clean'):
    report('prereg(not cron/kanban)', lambda s: s not in ('cron', 'kanban'), key)
    report('posthoc strict(gui/tui/desktop/local)', lambda s: s in STRICT, key)
