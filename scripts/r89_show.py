"""r89: print own ledger rows (hypothesis, metric, verdict, next) and notes. Usage: python3 -I r89_show.py"""
from pathlib import Path

LAB = Path("/Volumes/sandbox/tek/rsi-lab")
WANT = {1, 2, 8, 9, 11, 15, 17, 25, 26, 36, 40, 47, 48, 49, 57, 59}
for line in (LAB / "tracks/velocity/LEDGER.md").read_text().split("\n"):
    c = line.split(" | ")
    head = c[0].lstrip("| ").strip()
    if head.isdigit() and int(head) in WANT:
        print(head, "::", c[2][:260], "\n  M:", c[4][:480], "\n  V:", c[5][:160], "\n  N:", c[-1][:260])
for n in (69, 70, 71, 72, 74, 76):
    print(f"\n== note r{n}")
    print((LAB / f"wt/velocity/notes/r{n}.md").read_text()[:2600])
