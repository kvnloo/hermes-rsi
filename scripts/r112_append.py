"""r112: append one ledger row (append only, refuses a second r112 row)."""
import subprocess
import time

L = "/Volumes/sandbox/tek/rsi-lab/tracks/velocity/LEDGER.md"
W = "/Volumes/sandbox/tek/rsi-lab/wt/velocity"
sha = subprocess.check_output(["git", "-C", W, "rev-parse", "--short", "HEAD"], text=True).strip()
old = open(L, encoding="utf-8").read()
assert old.endswith("\n") and "\n| 112 |" not in old
cells = [
    "112",
    time.strftime("%FT%TZ", time.gmtime()) + " (clock read at row write)",
    "The 71 positive tek turns in work/p7 (or the about 281 expected after labelling the pool) give 80% power for an "
    "external T1 or T2 test at half the frozen effect (required-n count, rule written before run)",
    sha + " (rule + script ddb6972 before run; scripts/r112_required_n.py, notes/r112_rule.md, notes/r112.md; "
    "results/r112_required_n.json); no model change, no labels bought, nothing scored on p7",
    "frozen split: T1 latent 0.229 vs central 0.199 (+0.030, CI 0.016..0.043); T2 top1 0.320 vs majority 0.183 "
    "(+0.137, CI 0.044..0.231). Needed at half effect: T1 360, T2 871 queries (full effect 90, 218); on hand 71 "
    "(53 sessions), about 281 reachable. Wake checks: (a) 333/24 vs 490/55 at 15.2 h after SNAP, (b) 5 fired 0 "
    "non-kanban, (c) 0 of 4, (d) no reply seen (1 tek keyword hit at the earlier encoded blob; poteto 0 of 0 so no "
    "positive control; pc 0 of 8); data.db 221 rows, fired 27",
    "DROP (T1 and T2 external-test lanes on this pool; T1 rests on the half-effect choice; advisor consulted before "
    "only: second call rate-limited twice, results and diff not reviewed)",
    "1",
    "paused per P9; orchestrator: stop scheduling velocity until a wake condition is met; T1 may reopen only under a "
    "new rule written before any p7 scoring; holdout unspent",
]
assert not any("|" in c or "\n" in c for c in cells)
with open(L, "a", encoding="utf-8") as f:
    f.write("| " + " | ".join(cells) + " |\n")
print("appended r112", sha)
