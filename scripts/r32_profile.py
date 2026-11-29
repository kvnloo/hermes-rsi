"""r32 step 1-3: recover profile for r8 new_turns by sid -> sessions.id in the 3 state.db (read-only); counts only, no outcomes.
usage: python -I r32_profile.py <work_dir> <out.json>"""
import json, sqlite3, sys, os, collections
from pathlib import Path
work = Path(sys.argv[1])
P = ["tek", "poteto", "pc"]
dbs = {}
for p in P:
    path = os.path.expanduser("~/.hermes/profiles/") + p + "/state.db"
    dbs[p] = sqlite3.connect("file:" + path + "?mode=ro&immutable=1", uri=True)
rows = [json.loads(l) for l in open(work / "r8/new_turns.jsonl")]
cache = {}
out = collections.Counter()
sess = collections.defaultdict(set)
for r in rows:
    s = r["sid"]
    if s not in cache:
        cache[s] = [p for p in P if dbs[p].execute("select 1 from sessions where id=?", (s,)).fetchone()]
    k = "+".join(cache[s]) or "none"
    out[k] += 1
    sess[k].add(s)
res = {"n_rows": len(rows), "turns_by_profile": dict(out), "sessions_by_profile": {k: len(v) for k, v in sess.items()},
       "agents": dict(collections.Counter(r["agent"] for r in rows))}
Path(sys.argv[2]).write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
