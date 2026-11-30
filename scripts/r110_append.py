"""Append the r110 row to the track ledger and the worktree copy. Usage: r110_append.py <note commit sha>"""
import sys
import time

now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
row = (
    f"| 110 | {now} (system clock at row write; wake checks 11:25-11:27Z) | none run (null round): wake conditions "
    f"re-checked; reply search part A after 11:19Z with control | {sys.argv[1]} (notes_tokenomics/r110.md, "
    "scripts/r110_reply.py) + final row commit (scripts/r110_append.py); no model change | no metric measured, not "
    "harness.json; data.db 220 rows, fired 27 (+0 rows, +0 fired vs r109; bar 60; immutable read, lower bound), 15 "
    "cols, no cost/outcome; tek token_count 0/443823; r91 kanban count eligible 23 of 107 (+1), single look unspent; "
    "PROPOSALS/NORTHSTAR mtimes unchanged; Glob found no STOP file (lab root, rounds/, rounds/r110/); reply search "
    "0 matching user rows after 11:19:00Z in tek/poteto/pc (query starts 11:25:48-11:26:56Z; control since 10:00Z: "
    "7, 1, 0); not searched: Claude Code sessions, rows with a display_kind, kanban/subagent/cron rows, other "
    "profiles; velocity rows 108-109 and failures rows 109-110 show no tokens handover | INCONCLUSIVE (null round; "
    "ADVISOR NOT CONSULTED: the one call returned rate-limited, so the before/after consultation rule was not met) | "
    "2 (3 unmeasured) | unchanged: wake checks only (fired >=60, eligible >= bar, cost/outcome column, token_count "
    "populated, or PROPOSALS/NORTHSTAR change); next reply cutoff at or before 11:25:00Z; blocked on Kevin: P8 "
    "pause, else P3 -> P1 -> P5 -> P6 |\n"
)
for path in ("/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/LEDGER.md",
             "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/LEDGER.md"):
    with open(path, "a") as f:
        f.write(row)
print(row)
