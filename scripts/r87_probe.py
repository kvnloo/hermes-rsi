"""Stat only (no listing, no reads): is the MiniLM cache absent or unreadable? Also post-SNAP ask makeup (no latency)."""
import os, re, sqlite3, collections
m = 'models--sentence-transformers--all-MiniLM-L6-v2'
for root in ('/Users/kvn/.cache/huggingface/hub', '/Users/kvn/.hermes/profiles/poteto/home/.cache/huggingface/hub',
             '/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi'):
    for p in (root, root + '/' + m):
        try:
            os.stat(p); print('exists', p)
        except OSError as e:
            print(type(e).__name__, p)
INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
SNAP, END = 1795984893, 1796019127
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
src = dict(c.execute("select id,source from sessions"))
S, P = set(), collections.defaultdict(list)
for sid, role, ts, t in c.execute("select session_id,role,timestamp,content from messages where timestamp<=? order by timestamp,id", (END,)):
    if src.get(sid) not in ('gui', 'tui', 'desktop', 'local'): continue
    if ts <= SNAP: S.add(sid)
    else: P[sid].append((role, ts, t if isinstance(t, str) else str(t)))
loc = []
for sid, ms in P.items():
    if sid in S or ms[-1][1] > END - 1800 or src[sid] != 'local': continue
    loc += [t for r, _, t in ms if r == 'user' and not INJ.match(t)]
heads = collections.Counter(t[:40] for t in loc)
print('primary local user msgs', len(loc), 'distinct 40-char heads', len(heads))
for h, n in heads.most_common(6): print(n, repr(h))
