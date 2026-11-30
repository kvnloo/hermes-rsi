"""Append the r111 row to the track ledger and the worktree copy. Usage: r111_append.py <note commit sha>"""
import sys
import time

now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
row = (
    f"| 111 | {now} (system clock at row write; wake checks about 11:31-11:33Z) | none run (null round): wake "
    f"conditions re-checked; reply search part A after 11:25Z with control | {sys.argv[1]} (notes_tokenomics/r111.md, "
    "scripts/r111_reply.py) + final row commit (scripts/r111_append.py); no model change | no metric measured, not "
    "harness.json; data.db 221 rows, fired 27 (+1 row, +0 fired vs r110; bar 60; immutable read, lower bound), 15 "
    "cols, no cost/outcome; tek token_count 0/443957; r91 kanban count eligible 24 of 107 (+1), single look unspent; "
    "PROPOSALS/NORTHSTAR mtimes unchanged; Glob found no STOP file (tracks/, lab root, rounds/, rounds/r111/); reply "
    "search 0 matching user rows after 11:25:00Z in tek/poteto/pc (query starts 11:32:22-11:33:06Z; control since "
    "10:00Z: 7, 1, 0); not searched: Claude Code sessions, rows with a display_kind, kanban/subagent/cron rows, other "
    "profiles; velocity row 110 and failures row 111 show no tokens handover | INCONCLUSIVE (null round; advisor "
    "consulted before and after) | 2 (3 unmeasured) | unchanged: wake checks only (fired >=60, eligible >= bar, "
    "cost/outcome column, token_count populated, or PROPOSALS/NORTHSTAR change); next reply cutoff at or before "
    "11:32:00Z; blocked on Kevin: P8 pause, else P3 -> P1 -> P5 -> P6 |\n"
)
for path in ("/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/LEDGER.md",
             "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/LEDGER.md"):
    with open(path, "a") as f:
        f.write(row)
print(row)
