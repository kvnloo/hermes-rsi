"""r98: append one row to the velocity ledger (append only, refuses a second r98 row)."""
import subprocess
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 98 |" not in old
cells = [
    "98",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write; checks about 09:05-09:07Z)",
    "none run (null round): is any P9 wake condition met",
    sha + " (notes/r98.md, scripts/r98_append.py; r92_wake.py and r90_count.py rerun unchanged); no model change",
    "no model metric, no scoring: (a) tek primary 220 asks / 13 sessions at 12.42 h after SNAP (gate 490/55; 227/14 in r97); "
    "(b) 4 new fired since r57 over 4 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); "
    "(c) 0 of 4 non-kanban fires have a later user-role message in the same session (unfiltered upper bound); "
    "(d) no reply seen (file mtimes, STATUS.md, last 3 rounds.jsonl rows, lab root listing: no STOP file); data.db 208 rows, fired 26",
    "INCONCLUSIVE (null round; advisor consulted before and after)",
    "1",
    "stay paused (P9 already asks the orchestrator to stop scheduling velocity); until a wake condition is met rerun only "
    "r92_wake.py and r90_count.py; sessions bind gate (a), r97's rough date (about 2026-12-01 evening UTC) is unreliable; holdout unspent",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
