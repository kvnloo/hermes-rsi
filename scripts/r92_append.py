"""r92: append the ledger row, checking integrity before and after. Run once."""
import subprocess
import sys
import time
from pathlib import Path

LAB = Path("/Volumes/sandbox/tek/rsi-lab")
ledger = LAB / "tracks/velocity/LEDGER.md"
check = [sys.executable, "-I", str(LAB / "wt/velocity/scripts/ledger_check.py")]
assert subprocess.run(check).returncode == 0
assert "\n| 92 |" not in ledger.read_text(encoding="utf-8")
now = time.strftime("%FT%TZ", time.gmtime())
cells = [
    "92",
    f"{now} (date -u at row write; checks about 07:21Z)",
    "none run (null round): is any P9 wake condition met",
    "1097ae8 (scripts/r92_wake.py, notes/r92.md; script run before commit), final commit; no model change",
    "no model metric, no scoring: (a) tek primary 78 asks / 11 sessions (gate 490/55; 57/9 at 07:10Z, lumpy idle filter); "
    "(b) 3 new fired since r57, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); (c) rechecked: 0 of 4 non-kanban fires "
    "have a later user message in the same session; (d) no Kevin reply seen (file mtimes and STATUS.md only); data.db 206 "
    "rows, fired 25; refresh/retrain not rerun (r72 blocked on labels and cutoff, not encoder; r8, r25)",
    "INCONCLUSIVE (null round; advisor consulted before and after)",
    "1",
    "stay paused; gate (a) not expected before about 2026-12-02 (rough projection from 78 asks in 10.7 h); until then a "
    "round only reruns r92_wake.py and r90_count.py; holdout unspent",
]
assert not any("|" in c for c in cells)
row = "| " + " | ".join(cells) + " |\n"
assert ledger.read_text(encoding="utf-8").endswith("\n")
with ledger.open("a", encoding="utf-8") as f:
    f.write(row)
assert subprocess.run(check).returncode == 0
print("appended", now)
