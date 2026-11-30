"""r111: append one ledger row (append only, refuses a second r111 row)."""
import subprocess
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 111 |" not in old
cells = [
    "111",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write)",
    "Rule-3 label budget (3 batches = up to 180 turns/round) can power 'shipped T3 AUC CI lower > 0.5' on tek turns "
    "within a few rounds (feasibility count, no prereg)",
    sha + " (scripts/r111_count.py, r111_power.py, notes/r111.md; results/r111_count.json, r111_power.json; scripts run "
    "before commit); no model change, no labels bought, nothing scored",
    "no model metric. tek pool in tokenomics' work/p7: 1000 turns, 253 already labelled (71 pos, scored pooled in r33), "
    "747 unlabelled (154 sessions, 59 new; 5 rounds). Power at true AUC 0.554: unlabelled-only 0.31 (session scaling) "
    "to 0.56 (turn scaling), all-tek 0.33 to 0.69; 80% needs ~1312 labels > pool. r33 second look at ~650 withdrawn "
    "(<=0.50). Wake checks unchanged: (a) 333/24 vs 490/55, (b) 5 fired 0 non-kanban, (c) 0 of 4, (d) no reply seen; "
    "data.db 220 rows, fired 27",
    "DROP (T3 label-buy lane; existing pool cannot reach 80% power; advisor consulted before and on results)",
    "1",
    "zero spend: check other lanes then required-n for T1/T2 on the 71 positive tek p7 turns before any prereg; P9 pause "
    "and wake conditions stand; label only under work/velocity and after settling which profile hermes chat writes to",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
print("appended r111", sha)
