"""r109: append one ledger row (append only, refuses a second r109 row)."""
import subprocess
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 109 |" not in old
cells = [
    "109",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write; checks about 11:17-11:19Z)",
    "none run (null round): is any P9 wake condition met",
    sha + " (notes/r109.md, scripts/r109_append.py; r90_count.py, r92_wake.py and r102_reply.py rerun unchanged); "
    "no model change",
    "no model metric, no scoring: (a) tek primary 333 asks / 24 sessions at 14.62 h after SNAP (gate 490/55; 329/23 in "
    "r108); (b) 5 new fired since r57 over 5 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban; 4/4 in r108; "
    "unmet on fire and non-kanban counts); (c) 0 of 4 all-time non-kanban fires have a later user-role message in the "
    "same session (unfiltered upper bound); (d) no reply seen (keyword search since 00:00Z: 1 tek hit at the same "
    "01:03:54Z encoded blob, poteto 0 of 0 owner-like rows so no positive control, pc 0 of 8; BRIEF/PROPOSALS/NORTHSTAR "
    "mtimes show nothing after r100's write; no STOP file seen); data.db 220 rows, fired 27",
    "INCONCLUSIVE (null round; advisor consulted before and after)",
    "1",
    "paused per P9; orchestrator: stop scheduling velocity until a wake condition is met; all 4 non-kanban fires date "
    "from 11-20..21, so (c) has nothing newer to test; rerun only the wake checks; holdout unspent",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
print("appended r109", sha)
