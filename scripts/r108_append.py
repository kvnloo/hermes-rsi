"""r108: append the ledger row to the tracks ledger and copy it to the worktree."""
import shutil

SRC = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/LEDGER.md"
DST = "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/LEDGER.md"
ROW = " | ".join([
    "| 108",
    "2026-11-30T11:15:18Z (date -u read before row write; wake checks about 11:12Z)",
    "none run (null round): wake conditions re-checked; reply search part A after 11:03Z with control",
    "4c34ed7 (notes_tokenomics/r108.md, scripts/r108_reply.py, scripts/r108_pc_control.py) + final row commit "
    "(note amendments, scripts/r108_append.py); no model change",
    "no metric measured, not harness.json; data.db 219 rows, fired 26 (+0 rows, +0 fired vs r107; bar 60; immutable "
    "read, lower bound), 15 cols, no cost/outcome; tek token_count 0/443468; r91 kanban count eligible 22 of 107 (+1), "
    "single look unspent; PROPOSALS/NORTHSTAR mtimes unchanged; Glob found no STOP file (lab root, rounds/, "
    "rounds/r108/); reply search 0 matching user rows after 11:03:00Z (tek to 11:12:52Z, poteto to 11:14:14Z, pc to "
    "11:14:17Z, query starts; control since 10:00Z: 7, 1, 0; pc positive control 81 rows all-time, newest "
    "08:21:12Z); not searched: Claude Code sessions, rows with a display_kind, kanban/subagent/cron rows, other "
    "profiles; velocity and failures rows 106-108 read, no tokens handover seen",
    "INCONCLUSIVE (null round; advisor consulted before and after)",
    "2 (3 unmeasured)",
    "unchanged: wake checks only (fired >=60, eligible >= bar, cost/outcome column, token_count populated, or "
    "PROPOSALS/NORTHSTAR change); next reply cutoff at or before 11:12:00Z, pc control need not be rerun; blocked on "
    "Kevin: P8 pause, else P3 -> P1 -> P5 -> P6 |",
])
with open(SRC, "a") as f:
    f.write(ROW + "\n")
shutil.copyfile(SRC, DST)
