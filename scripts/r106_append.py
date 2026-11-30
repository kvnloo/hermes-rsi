"""r106: append one ledger row (append only, refuses a second r106 row)."""
import subprocess
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 106 |" not in old
cells = [
    "106",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write; checks about 10:53-10:58Z)",
    "none (null round): is any P9 wake condition met; plus the two descriptive r104 follow-ups (no prereg, no pass bar)",
    sha + " (notes/r106.md, scripts/r106_*.py; r90_count.py, r92_wake.py and r102_reply.py rerun unchanged); no model change",
    "no model metric, no scoring: (a) tek primary 329 asks / 23 sessions at 14.21 h after SNAP (gate 490/55; 303/22 in "
    "r105); (b) 4 new fired since r57 over 4 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); (c) 0 of 4 "
    "non-kanban fires have a later user-role message in the same session (unfiltered upper bound); (d) no reply to "
    "velocity seen since 11-30 00:00Z, and none seen among the post-P9 keyword hits on 11-29; '3 ya sure' referent not "
    "established; data.db 218 rows, fired 26",
    "INCONCLUSIVE (null round; advisor consulted before only: second call rate-limited, results and diff not reviewed)",
    "1",
    "paused per P9; orchestrator: stop scheduling velocity until a wake condition is met; rerun only the wake checks; "
    "holdout unspent",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
print("appended r106", sha)
