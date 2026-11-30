"""r96: append one row to the velocity ledger (append only, refuses a second r96 row)."""
import subprocess
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 96 |" not in old
cells = [
    "96",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write; checks 08:29-08:30Z)",
    "none run (null round): is any P9 wake condition met",
    sha + " (notes/r96.md, scripts/r96_append.py; r92_wake.py and r90_count.py rerun unchanged); no model change",
    "no model metric, no scoring: (a) tek primary 195 asks / 14 sessions at 11.82 h after SNAP (gate 490/55; 131/12 in r95, not monotonic); "
    "(b) 4 new fired since r57 over 4 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); "
    "(c) 0 of 4 non-kanban fires have a later user message in the same session (r84 definition); "
    "(d) no reply seen (file mtimes, STATUS.md, last 3 rounds.jsonl rows, lab root listing: no STOP file); data.db 208 rows, fired 26",
    "INCONCLUSIVE (null round; advisor consulted before and after)",
    "1",
    "stay paused; until a wake condition is met rerun only r92_wake.py and r90_count.py; sessions bind gate (a), rough straight-line "
    "date about 2026-12-01 to 12-02; holdout unspent; orchestrator: please skip velocity until then (loop.sh has no per-track skip)",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
