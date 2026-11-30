"""r97: append one row to the velocity ledger (append only, refuses a second r97 row)."""
import subprocess
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 97 |" not in old
cells = [
    "97",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write; checks about 08:48Z)",
    "none run (null round): is any P9 wake condition met",
    sha + " (notes/r97.md, scripts/r97_append.py; r92_wake.py and r90_count.py rerun unchanged); no model change",
    "no model metric, no scoring: (a) tek primary 227 asks / 14 sessions at 12.12 h after SNAP (gate 490/55; 195/14 in r96); "
    "(b) 4 new fired since r57 over 4 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); "
    "(c) 0 of 4 non-kanban fires have a later user message in the same session (r84 definition); "
    "(d) no reply seen (file mtimes, STATUS.md, last 3 rounds.jsonl rows, lab root listing: no STOP file); data.db 208 rows, fired 26",
    "INCONCLUSIVE (null round; advisor consulted before and after)",
    "1",
    "stay paused (P9 already asks the orchestrator to stop scheduling velocity); until a wake condition is met rerun only "
    "r92_wake.py and r90_count.py; sessions bind gate (a), rough straight-line date about 2026-12-01 evening UTC; holdout unspent",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
