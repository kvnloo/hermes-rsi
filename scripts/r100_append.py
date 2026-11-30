"""r100: append one row to the velocity ledger and one P9 note to PROPOSALS (append only, refuses a rerun)."""
import subprocess
import time

T = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(T + "LEDGER.md", encoding="utf-8").read()
assert old.endswith("\n") and "\n| 100 |" not in old
prop = open(T + "PROPOSALS.md", encoding="utf-8").read()
assert "## P9 note (r100)" not in prop
cells = [
    "100",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write; checks about 09:41-09:44Z)",
    "none run (null round): is any P9 wake condition met",
    sha + " (notes/r100.md, scripts/r100_append.py; r92_wake.py and r90_count.py rerun unchanged; "
    "this script also appends a P9 note to PROPOSALS.md); no model change",
    "no model metric, no scoring: (a) tek primary 258 asks / 16 sessions at 13.04 h after SNAP (gate 490/55; 222/13 in r99); "
    "(b) 4 new fired since r57 over 4 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); "
    "(c) 0 of 4 non-kanban fires have a later user-role message in the same session (unfiltered upper bound); "
    "(d) no reply seen (file mtimes, STATUS.md, lab root listing: no STOP file; session stores not searched); "
    "data.db 210 rows, fired 26",
    "INCONCLUSIVE (null round; advisor consulted before and after)",
    "1",
    "orchestrator: stop scheduling velocity (P9); arithmetic, not a finding: sessions bind gate (a), roughly 15-32 h "
    "more (about 50-110 null rounds); recheck about daily; holdout unspent",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(T + "LEDGER.md", "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
with open(T + "PROPOSALS.md", "a", encoding="utf-8") as f:
    f.write(("" if prop.endswith("\n") else "\n") +
            "\n## P9 note (r100): cost of waiting\n"
            "- What: stop scheduling velocity rounds; recheck gate (a) about once a day.\n"
            "- Evidence (arithmetic on ledger counts, not a finding): 16 of 55 sessions 13.04 h after SNAP; at "
            "1.23-2.65 sessions/h about 15-32 h remain (non-monotonic series), about 50-110 null rounds at one per "
            "18 min.\n"
            "- Risk: a wake is noticed up to a day late. Undo: restart the loop.\n")
print("appended r100", sha)
