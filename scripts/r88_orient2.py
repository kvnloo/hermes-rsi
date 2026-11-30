"""r88 orientation: which genuine velocity rows survive anywhere (read only)."""
import re
import subprocess
from pathlib import Path

LAB = Path("/Volumes/sandbox/tek/rsi-lab")
WT = LAB / "wt/velocity"


def git(*a):
    return subprocess.run(["git", "-C", str(WT), *a], capture_output=True, text=True).stdout


def rows(text):
    return [(int(m.group(1)), line) for line in text.split("\n") if (m := re.match(r"^\|\s*(\d+)\s*\|", line))]


other = set()
for t in ("failures", "tokenomics"):
    other |= {r[1] for r in rows((LAB / f"tracks/{t}/LEDGER.md").read_text())}

sources = {}
commits = git("log", "--format=%h", "--", "LEDGER.md").split()
for c in commits:
    sources["git:" + c] = git("show", f"{c}:LEDGER.md")
for p in WT.rglob("*ledger*"):
    if p.is_file():
        sources["file:" + str(p.relative_to(WT))] = p.read_text()
for name, text in sources.items():
    rs = rows(text)
    own = [n for n, s in rs if s not in other]
    nums = [n for n, _ in rs]
    print(name, "rows", len(rs), "range", (min(nums), max(nums)) if nums else None,
          "own", len(own), (min(own), max(own)) if own else None)

own = {}
for text in sources.values():
    for n, s in rows(text):
        if s not in other:
            own.setdefault(n, set()).add(s)
print("rounds with a non-copied velocity row in git/copies:", sorted(own))
for n in sorted(own)[:6]:
    for s in own[n]:
        print(s[:200])
# other places a row 1 might live
for p in list((LAB / "rounds").glob("r00[1-3]/velocity.json")):
    print(p, p.stat().st_size, p.read_text()[:300])
