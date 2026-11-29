import sqlite3, re, collections, sys
INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
SNAP = 1795984893
for prof in ('pc','poteto','tek'):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{prof}/state.db?mode=ro", uri=True)
    src = dict(c.execute("select id,source from sessions"))
    S = collections.defaultdict(list)
    for sid, role, ts, content in c.execute("select session_id,role,timestamp,content from messages order by timestamp,id"):
        if src.get(sid) in ('cron','kanban'): continue
        S[sid].append((role, ts, content if isinstance(content,str) else str(content)))
    for label, sel in (('all', lambda ts: True), ('post-SNAP', lambda ts: ts > SNAP)):
        n=0; ss=0; bysrc=collections.Counter()
        for sid, m in S.items():
            seen=set(); k=0
            m2=[x for x in m if sel(x[1])]
            for i,(r,ts,t) in enumerate(m2):
                if r=='user' and not INJ.match(t) and t not in seen:
                    seen.add(t)
                    if any(x[0]=='assistant' for x in m2[i+1:i+200]): k+=1
            if k: ss+=1; n+=k; bysrc[src.get(sid)]+=k
        print(prof, label, 'asks', n, 'sessions', ss, dict(bysrc))
