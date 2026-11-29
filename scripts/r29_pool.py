import sys, json, random
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/sidecar")
from pathlib import Path
from rsi_sidecar.sources import collect

H = Path("~/.hermes/profiles").expanduser()
src = []
for p in ("tek", "poteto", "pc"):
    src.append({"type": "hermes_state", "path": str(H / p / "state.db")})
turns = collect(src)
R = Path("/Volumes/sandbox/tek/rsi-lab")
frozen = set()
for l in open(R / "work/tokenomics/turns.jsonl"):
    frozen.add(json.loads(l)["key"])
pool = sorted((t for t in turns if t.key not in frozen), key=lambda t: t.key)
random.Random(29).shuffle(pool)
out = R / "work/p7"
out.mkdir(exist_ok=True)
(out / "turns.jsonl").write_text("".join(t.to_json() + "\n" for t in pool[:180]))
(out / "pool_order.jsonl").write_text("".join(t.to_json() + "\n" for t in pool))
json.dump({"seed": 29, "total": len(turns), "pool": len(pool), "order_keys": [t.key for t in pool]}, open(R / "tracks/tokenomics/results/r29_order.json", "w"))
print(len(turns), len(pool))
