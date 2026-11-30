"""r108: append one ledger row (append only, refuses a second r108 row)."""
import subprocess
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 108 |" not in old
cells = [
    "108",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write; checks about 11:08Z)",
    "none run (null round): is any P9 wake condition met",
    sha + " (notes/r108.md, scripts/r108_append.py; r90_count.py, r92_wake.py and r102_reply.py rerun unchanged); "
    "no model change",
    "no model metric, no scoring: (a) tek primary 329 asks / 23 sessions at 14.44 h after SNAP (gate 490/55; 329/23 in "
    "r107); (b) 4 new fired since r57 over 4 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); (c) 0 of 4 "
    "all-time non-kanban fires have a later user-role message in the same session (unfiltered upper bound); (d) no "
    "reply seen (keyword search since 00:00Z: 1 tek hit at the earlier false positive's time, poteto 0, pc 0); "
    "data.db 219 rows, fired 26",
    "INCONCLUSIVE (null round; advisor NOT consulted: rate-limited on the one attempt)",
    "1",
    "paused per P9; orchestrator: stop scheduling velocity until a wake condition is met; rerun only the wake checks; "
    "holdout unspent",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
print("appended r108", sha)
