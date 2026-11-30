"""Append the r109 row to the track ledger and the worktree copy. Usage: r109_append.py <note commit sha>"""
import sys
import time

now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
row = (
    f"| 109 | {now} (system clock at row write; wake checks 11:19-11:21Z) | none run (null round): wake conditions "
    f"re-checked; reply search part A after 11:12Z with control | {sys.argv[1]} (notes_tokenomics/r109.md, "
    "scripts/r109_reply.py) + final row commit (scripts/r109_append.py); no model change | no metric measured, not "
    "harness.json; data.db 220 rows, fired 27 (+1 row, +1 fired vs r108; bar 60; immutable read, lower bound), 15 "
    "cols, no cost/outcome; tek token_count 0/443696; r91 kanban count eligible 22 of 107 (+0), single look unspent; "
    "PROPOSALS/NORTHSTAR mtimes unchanged; Glob found no STOP file (lab root, rounds/, rounds/r109/); reply search "
    "0 matching user rows after 11:12:00Z in tek/poteto/pc (query starts 11:19:48-11:20:57Z; control since 10:00Z: "
    "7, 1, 0); not searched: Claude Code sessions, rows with a display_kind, kanban/subagent/cron rows, other "
    "profiles; last velocity and failures rows show no tokens handover | INCONCLUSIVE (null round; ADVISOR NOT "
    "CONSULTED: the one call returned rate-limited, so the before/after consultation rule was not met) | "
    "2 (3 unmeasured) | unchanged: wake checks only (fired >=60, eligible >= bar, cost/outcome column, token_count "
    "populated, or PROPOSALS/NORTHSTAR change); next reply cutoff at or before 11:19:00Z; blocked on Kevin: P8 "
    "pause, else P3 -> P1 -> P5 -> P6 |\n"
)
for path in ("/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/LEDGER.md",
             "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/LEDGER.md"):
    with open(path, "a") as f:
        f.write(row)
print(row)
