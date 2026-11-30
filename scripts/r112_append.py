"""Append the r112 row to the track ledger and the worktree copy. Usage: r112_append.py <note commit sha>"""
import sys
import time

now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
row = (
    f"| 112 | {now} (system clock at row write; wake checks about 11:39-11:40Z) | none run (null round): wake "
    f"conditions re-checked; reply search part A after 11:32Z with control | {sys.argv[1]} (notes_tokenomics/r112.md, "
    "scripts/r112_wake.py) + final row commit (scripts/r112_append.py); no model change | no metric measured, not "
    "harness.json; data.db 221 rows, fired 27 (+0 rows, +0 fired vs r111; bar 60; immutable read, lower bound), 15 "
    "cols, no cost/outcome; tek token_count 0/443992; r91 kanban count eligible 27 of 107 (+3), single look unspent; "
    "PROPOSALS/NORTHSTAR mtimes unchanged; Glob found no STOP file (tracks/, lab root, rounds/); reply search 0 "
    "matching user rows after 11:32:00Z in tek/poteto/pc (query starts 11:39:51-11:40:17Z; control since 10:00Z: 7, "
    "1, 0); not searched: Claude Code sessions, rows with a display_kind, kanban/subagent/cron rows, other profiles; "
    "last velocity and failures rows (111, first 1500 chars) show no tokens handover | INCONCLUSIVE (null round; "
    "advisor consulted before and after) | 2 (3 unmeasured) | unchanged: wake checks only (fired >=60, eligible >= "
    "bar, cost/outcome column, token_count populated, or PROPOSALS/NORTHSTAR change); next reply cutoff at or before "
    "11:39:00Z; blocked on Kevin: P8 pause, else P3 -> P1 -> P5 -> P6 |\n"
)
for path in ("/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/LEDGER.md",
             "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/LEDGER.md"):
    with open(path, "a") as f:
        f.write(row)
print(row)
