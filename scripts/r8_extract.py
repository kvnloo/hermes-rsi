"""r8 step 1: extract post-Nov-20 turns (poteto, tek, pc state.db, read-only) not already in turns.jsonl.
usage: python -I r8_extract.py <sidecar_dir> <work_dir>"""
import collections, json, sys
sys.path.insert(0, sys.argv[1])
from rsi_sidecar.sources import collect

work = sys.argv[2]
ts = collect([{"type": "hermes_state", "path": f"/Users/kvn/.hermes/profiles/{p}/state.db"} for p in ("poteto", "tek", "pc")])
old = {json.loads(l)["key"] for l in open(f"{work}/turns.jsonl")}
new = [t for t in ts if t.key not in old and t.started >= "2026-11-20 01:42"]
print(len(ts), len(new))
print(collections.Counter(t.started[:10] for t in new).most_common(12))
open(f"{work}/r8/new_turns.jsonl", "w").write("".join(t.to_json() + "\n" for t in new))
