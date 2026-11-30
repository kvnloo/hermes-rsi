"""r105: write the round note and append one ledger row (append only, refuses a second r105 row)."""
import subprocess
import sys
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
FACTS = (
    "(a) tek primary 303 asks / 22 sessions at 14.13 h after SNAP (gate 490/55; 303/22 in r104); "
    "(b) 4 new fired since r57 over 4 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); "
    "(c) 0 of 4 non-kanban fires have a later user-role message in the same session (unfiltered upper bound); "
    "(d) r102 keyword search: 1 hit in tek, same timestamp as the earlier false positive, 0 in poteto and pc; "
    "data.db 218 rows, fired 26"
)
if sys.argv[1:] == ["note"]:
    with open(W + "/notes/r105.md", "x", encoding="utf-8") as f:
        f.write(
            "# r105 (null round)\n\nQuestion: is any P9 wake condition met? No.\n\n"
            + FACTS.replace("; ", "\n\n")
            + "\n\nRun about 10:49Z: r90_count.py, r92_wake.py, r102_reply.py, unchanged, read only. "
            "No model change, no scoring, holdout unspent.\n\n"
            "Process gap: the advisor returned 'rate-limited' on the first call, so neither of the two "
            "required consultations happened this round. It was not retried.\n"
        )
    sys.exit()
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 105 |" not in old
cells = [
    "105",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write; checks about 10:49Z)",
    "none run (null round): is any P9 wake condition met",
    sha + " (notes/r105.md, scripts/r105_append.py; r90_count.py, r92_wake.py and r102_reply.py rerun unchanged); no model change",
    "no model metric, no scoring: " + FACTS,
    "INCONCLUSIVE (null round; advisor NOT consulted: rate-limited on the one attempt)",
    "1",
    "paused per P9; orchestrator: stop scheduling velocity until a wake condition is met; holdout unspent",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
print("appended r105", sha)
