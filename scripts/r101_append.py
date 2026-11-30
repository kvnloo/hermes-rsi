"""r101: append one row to the velocity ledger (append only, refuses a second r101 row)."""
import subprocess
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 101 |" not in old
cells = [
    "101",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write; checks about 10:02-10:03Z)",
    "none run (null round): is any P9 wake condition met",
    sha + " (notes/r101.md, scripts/r101_append.py; r90_count.py and r92_wake.py rerun unchanged); no model change",
    "no model metric, no scoring: (a) tek primary 272 asks / 19 sessions at 13.35 h after SNAP (gate 490/55; 258/16 in r100); "
    "(b) 4 new fired since r57 over 4 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); "
    "(c) 0 of 4 non-kanban fires have a later user-role message in the same session (unfiltered upper bound); "
    "(d) no reply seen (file mtimes, STATUS.md, last 3 rounds.jsonl rows, lab root listing: no STOP file; session stores "
    "not searched); data.db 214 rows, fired 26",
    "INCONCLUSIVE (null round; advisor consulted before and after)",
    "1",
    "paused per P9; rerun only r90_count.py and r92_wake.py until a wake condition is met; holdout unspent",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
print("appended r101", sha)
