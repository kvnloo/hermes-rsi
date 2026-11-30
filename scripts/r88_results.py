"""r88: print the final `result` message of the velocity rounds 60-63 (rows lost from every ledger copy)."""
import json
from pathlib import Path

for n in range(60, 64):
    p = Path(f"/Volumes/sandbox/tek/rsi-lab/rounds/r{n:03d}/velocity.json")
    print("== round dir", p.parent.name, p.stat().st_mtime)
    print(json.loads(p.read_text()).get("result"))
