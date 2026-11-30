"""r104: append one row to the velocity ledger (append only, refuses a second r104 row)."""
import subprocess
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 104 |" not in old
cells = [
    "104",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write; checks about 10:39-10:44Z)",
    "none (null round): is any P9 wake condition met; plus a descriptive audit of the r102 reply search (no prereg, no pass bar)",
    sha + " (notes/r104.md, scripts/r104_*.py, run before commit; r90_count.py, r92_wake.py and r102_reply.py rerun unchanged); no model change",
    "no model metric, no scoring: (a) tek primary 303 asks / 22 sessions at 13.98 h after SNAP (gate 490/55; 303/22 in r103); "
    "(b) 4 new fired since r57 over 4 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); "
    "(c) 0 of 4 non-kanban fires have a later user-role message in the same session (unfiltered upper bound); "
    "(d) no reply to velocity seen; audit: 28 non-auto rows outside the source allowlist, all oneshot, scripted-looking "
    "from first 100 chars (1 author unknown); wider regex adds 9 allowlist hits, none seen to be a reply; data.db 216 rows, fired 26",
    "INCONCLUSIVE (null round; advisor consulted before and after)",
    "1",
    "paused per P9; rerun only the wake checks until a condition is met; search limits: bracket-prefixed rows not audited, "
    "terse replies without a keyword invisible, make the P-number pattern case-sensitive; forward-test prereg must split "
    "around the reported 10:01Z tek hook change; holdout unspent",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
print("appended r104", sha)
