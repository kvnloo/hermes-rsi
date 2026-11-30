"""r113: append one ledger row (append only, refuses a second r113 row). usage: r113_append.py <advisor note>"""
import subprocess
import sys
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 113 |" not in old
cells = [
    "113",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write; checks about 11:57Z)",
    "none run (null round): is any P9 wake condition met; plus the review r112 did not get",
    sha + " (notes/r113.md, scripts/r113_append.py; ledger_check.py, r90_count.py, r92_wake.py and r102_reply.py "
    "rerun unchanged); no model change",
    "no model metric, no scoring: (a) tek primary 333 asks / 24 sessions at 15.27 h after SNAP (gate 490/55; 333/24 "
    "in r112); (b) 5 new fired since r57 over 5 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); (c) 0 "
    "of 4 all-time non-kanban fires have a later user-role message in the same session (unfiltered upper bound); (d) "
    "no reply seen (keyword search since 00:00Z: 1 tek hit at the earlier encoded blob, poteto 0 of 0 so no positive "
    "control, pc 0 of 8); data.db 222 rows, fired 27. r112 review: required-n figures reproduce by hand from "
    "the JSON (script not rerun), rule commit ddb6972 predates the results file mtime, DROP unchanged",
    "INCONCLUSIVE (null round; " + sys.argv[1] + ")",
    "1",
    "paused per P9; orchestrator: stop scheduling velocity until a wake condition is met; rerun only the wake checks; "
    "holdout unspent",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
print("appended r113", sha)
