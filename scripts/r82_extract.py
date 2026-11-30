import sys, gzip, json, collections
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail
UNTIL = 1795937447.7247329  # r81 data cut (toolfail_split.json until)
out = []
for p in ("tek", "poteto", "pc"):
    for r in toolfail.extract(f"/Users/kvn/.hermes/profiles/{p}/state.db", p):
        if float(r["ts"]) > UNTIL:
            out.append(r)
with gzip.open("/Volumes/sandbox/tek/rsi-lab/work/failures/r82_rows.jsonl.gz", "wt") as f:
    for r in out:
        f.write(json.dumps(r) + "\n")
print(len(out), collections.Counter((r["profile"], r["cls"]) for r in out if r["cls"] == "tool_timeout"))
