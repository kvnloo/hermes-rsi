"""r27 gate: counts only. Calls after the r23 window end (max ts in r23_rows), kanban terminal; approval_timeouts vs bar 30."""
import gzip, json, sys, collections
sys.dont_write_bytecode = True
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from pathlib import Path
from rsi_sidecar import toolfail as T
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
end = max(json.loads(l)["ts"] for l in gzip.open(W / "r23_rows.jsonl.gz", "rt"))
rows = []
for p in ("tek", "poteto", "pc"):
    rows += T.extract(str(Path.home() / ".hermes/profiles" / p / "state.db"), p)
new = [r for r in rows if r["ts"] > end]
c = collections.Counter((r["source"], r["tool"] == "terminal", r["cls"] == "approval_timeout") for r in new)
print("r23 end ts", end, "new calls", len(new))
k = [r for r in new if r["source"] == "kanban" and r["tool"] == "terminal"]
n = sum(r["cls"] == "approval_timeout" for r in k)
print("kanban terminal calls", len(k), "approval_timeouts", n, "bar 30 ->", "PASS" if n >= 30 else "FAIL")
print({str(a): v for a, v in c.items() if a[2]})
