"""R90 (from r87_count): primary = gui/tui/desktop, non-straddling, idle >=30 min. R87 counts only (no latency computed): post-SNAP tek asks under r52's `asks(m, False)` filter, by source set."""
import sqlite3, re, collections, time
INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
STRICT = ('gui', 'tui', 'desktop', 'local'); SNAP = 1795984893
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
src = dict(c.execute("select id,source from sessions"))
pre, post = collections.defaultdict(list), collections.defaultdict(list)
for sid, role, ts, t in c.execute("select session_id,role,timestamp,content from messages order by timestamp,id"):
    if src.get(sid) in STRICT: (pre if ts <= SNAP else post)[sid].append((role, ts, t if isinstance(t, str) else str(t)))
n = 0; ss = collections.Counter(); straddle = 0; newtxt = set(); texts = collections.Counter()
for sid, m in post.items():
    seen = set(); b = []
    for i, (r, ts, t) in enumerate(m):
        if r == 'user' and not INJ.match(t) and t not in seen:
            seen.add(t); b.append(i)
    k = 0
    for x, i in enumerate(b):
        j = b[x+1] if x+1 < len(b) else len(m)
        if any(y[0] == 'assistant' for y in m[i+1:j]): k += 1; texts[m[i][1] if False else m[i][2]] += 1
    if k:
        n += k; ss[src[sid]] += 1; straddle += sid in pre
print('now', time.time(), 'SNAP', SNAP, 'post asks', n, 'sessions', sum(ss.values()), dict(ss), 'straddling', straddle)
print('distinct texts', len(texts), 'top repeat counts', sorted(texts.values(), reverse=True)[:5])

END = time.time(); pa = ps = 0; first = []
for sid, m in post.items():
    if src[sid] == "local" or sid in pre or END - m[-1][1] < 1800: continue
    seen = set(); b = []
    for i, (r, ts, t) in enumerate(m):
        if r == "user" and not INJ.match(t) and t not in seen:
            seen.add(t); b.append(i)
    k = sum(any(y[0] == "assistant" for y in m[i+1:(b[x+1] if x+1 < len(b) else len(m))]) for x, i in enumerate(b))
    if k: pa += k; ps += 1; first.append(m[0][1])
print("PRIMARY asks", pa, "(gate 490) sessions", ps, "(gate 55) hours since SNAP", round((END-SNAP)/3600, 2))
