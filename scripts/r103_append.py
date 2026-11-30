"""r103: append one row to the velocity ledger (append only, refuses a second r103 row)."""
import subprocess
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 103 |" not in old
cells = [
    "103",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write; checks about 10:28-10:30Z)",
    "none run (null round): is any P9 wake condition met",
    sha + " (notes/r103.md, scripts/r103_append.py; r90_count.py, r92_wake.py and r102_reply.py rerun unchanged); no model change",
    "no model metric, no scoring: (a) tek primary 303 asks / 22 sessions at 13.81 h after SNAP (gate 490/55; 278/20 in r102); "
    "(b) 4 new fired since r57 over 4 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); "
    "(c) 0 of 4 non-kanban fires have a later user-role message in the same session (unfiltered upper bound); "
    "(d) no reply to velocity seen: keyword-only search of tek/poteto/pc state.db since 00:00Z, 1 hit, the same "
    "false positive as r102; data.db 216 rows, fired 26",
    "INCONCLUSIVE (null round; advisor consulted before and after)",
    "1",
    "paused per P9; rerun only the wake checks until a condition is met; a forward-test prereg must report the split "
    "around the reported 10:01Z tek hook change; holdout unspent",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
print("appended r103", sha)
