import sqlite3, collections, re, hashlib
INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
out = []
for p in ['tek', 'poteto', 'pc']:
    c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro" % p, uri=True)
    S = {r[0]: r for r in c.execute("select id,parent_session_id,source,model,input_tokens,output_tokens,cache_write_tokens,started_at from sessions")}
    for sid, r in S.items():
        if r[1] and r[1] in S:
            continue
        tok = (r[4] or 0) + (r[5] or 0) + (r[6] or 0)
        if tok <= 0:
            continue
        ms = list(c.execute("select content from messages where session_id=? and role='user' order by timestamp", (sid,)))
        if len(ms) != 1 or not ms[0][0]:
            continue
        t = ms[0][0]
        out.append((p, r[2], r[3] or '', hashlib.md5(t[:300].encode()).hexdigest(), len(t), tok, r[7], bool(INJ.match(t))))
print("single-ask sessions", len(out))
print(collections.Counter((o[0], o[1]) for o in out).most_common(12))
print("unique ask hash", len({o[3] for o in out}))
print("injected-start", sum(o[7] for o in out))
print("models", collections.Counter(o[2] for o in out).most_common(8))
u = {}
for o in out:
    u.setdefault(o[3], o)
print("dedup n", len(u), collections.Counter(o[1] for o in u.values()).most_common(8))
