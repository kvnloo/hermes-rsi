"""Append the r113 ledger row with the clock read at write time."""
import time

ts = time.strftime("%FT%TZ", time.gmtime())
row = (
    f"| 113 | {ts} (system clock at row write; wake checks 11:55-11:56Z) "
    "| none run (null round): wake conditions re-checked; reply search part A after 11:39Z with control "
    "| 8398225 (notes_tokenomics/r113.md, scripts/r113_wake.py) + final row commit (scripts/r113_append.py); "
    "no model change "
    "| no metric measured, not harness.json; data.db 222 rows, fired 27 (+1 row, +0 fired vs r112; bar 60; "
    "immutable read, lower bound), 15 cols, no cost/outcome; tek token_count 0/444100; r91 kanban count eligible "
    "29 of 107 (+2), single look unspent; PROPOSALS/NORTHSTAR mtimes unchanged; Glob found no STOP file under the "
    "lab root; reply search 0 matching user rows after 11:39:00Z in tek/poteto/pc (query starts 11:55:55-11:56:04Z; "
    "control since 10:00Z: 7, 1, 0); not searched: Claude Code sessions, rows with a display_kind, "
    "kanban/subagent/cron rows, other profiles; velocity row 112 read in full, failures row 113 in part, no tokens "
    "handover seen "
    "| INCONCLUSIVE (null round; ADVISOR NOT CONSULTED: the one call returned rate-limited, so the before/after "
    "consultation rule was not met) "
    "| 2 (3 unmeasured) "
    "| unchanged: blocked on Kevin (P8 pause, else P3 -> P1 -> P5 -> P6); orchestrator: stop scheduling "
    "tokenomics until fired >= 60, r91 eligible >= 107, a cost/outcome column appears, or PROPOSALS/NORTHSTAR "
    "change; next reply-search cutoff <= 11:55:00Z |\n"
)
path = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/LEDGER.md"
with open(path, "rb") as f:
    old = f.read()
assert b"\n| 113 |" not in old
with open(path, "a") as f:
    f.write(("" if old.endswith(b"\n") else "\n") + row)
print(ts)
