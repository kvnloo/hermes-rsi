"""r93: append the ledger row, checking integrity before and after. Run once."""
import subprocess
import sys
import time
from pathlib import Path

LAB = Path("/Volumes/sandbox/tek/rsi-lab")
ledger = LAB / "tracks/velocity/LEDGER.md"
check = [sys.executable, "-I", str(LAB / "wt/velocity/scripts/ledger_check.py")]
assert subprocess.run(check).returncode == 0
assert "\n| 93 |" not in ledger.read_text(encoding="utf-8")
now = time.strftime("%FT%TZ", time.gmtime())
cells = [
    "93",
    f"{now} (date -u at row write; checks 07:42-07:43Z)",
    "none run (null round): is any P9 wake condition met",
    "2a1da94 (notes/r93.md; scripts/r92_wake.py and r90_count.py rerun unchanged), final commit; no model change",
    "no model metric, no scoring: (a) tek primary 75 asks / 9 sessions (gate 490/55; 78/11 in r92, not monotonic); "
    "(b) 4 new fired since r57 over 4 sessions, 0 non-kanban (bar 10 over 5 sessions, 3 non-kanban); (c) 0 of 4 non-kanban "
    "fires have a later user message in the same session (child sessions not followed); (d) no Kevin reply seen (file "
    "mtimes and STATUS.md only); data.db 208 rows, fired 26",
    "INCONCLUSIVE (null round; advisor consulted before and after)",
    "1",
    "stay paused; until a wake condition is met a round only reruns r92_wake.py and r90_count.py; holdout unspent",
]
assert not any("|" in c for c in cells)
row = "| " + " | ".join(cells) + " |\n"
assert ledger.read_text(encoding="utf-8").endswith("\n")
with ledger.open("a", encoding="utf-8") as f:
    f.write(row)
assert subprocess.run(check).returncode == 0
print("appended", now)
