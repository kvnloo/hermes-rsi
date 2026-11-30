"""r102: append one row to the velocity ledger (append only, refuses a second r102 row)."""
import subprocess
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 102 |" not in old
cells = [
    "102",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write; checks about 10:08Z)",
    "none run (null round): is any P9 wake condition met",
    sha + " (notes/r102.md, scripts/r102_reply.py, r102_append.py; r90_count.py and r92_wake.py rerun unchanged); no model change",
    "no model metric, no scoring: (a) tek primary 278 asks / 20 sessions at 13.45 h after SNAP (gate 490/55; 272/19 in r101); "
    "(b) 4 new fired since r57 over 4 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); "
    "(c) 0 of 4 non-kanban fires have a later user-role message in the same session (unfiltered upper bound); "
    "(d) no reply to velocity seen: keyword search of tek/poteto/pc state.db since 00:00Z found 1 false-positive hit; the "
    "09:44Z tek owner message (poteto mode, hold blockers, fix approval cards) names no velocity proposal; "
    "data.db 214 rows, fired 26",
    "INCONCLUSIVE (null round; advisor consulted before and after)",
    "1",
    "paused per P9; rerun only the wake checks until a condition is met; holdout unspent",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
print("appended r102", sha)
