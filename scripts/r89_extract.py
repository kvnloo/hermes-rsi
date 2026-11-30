"""r89: list, for rows 68-87 (ledger + notes), every rN<=63 citation and novelty phrase; print cited own/failures
rows side by side. Read only. Usage: python3 -I r89_extract.py"""
import re
from pathlib import Path

LAB = Path("/Volumes/sandbox/tek/rsi-lab")
ROW = re.compile(r"^\|\s*(\d+)\s*\|")


def rows(track):
    out = {}
    for s in (LAB / f"tracks/{track}/LEDGER.md").read_text().split("\n"):
        if m := ROW.match(s):
            out.setdefault(int(m.group(1)), s)
    return out


own, fail = rows("velocity"), rows("failures")
CITE = re.compile(r"\br(\d{1,2})(?:\s*-\s*r?(\d{1,2}))?\b")
NOVEL = re.compile(r"[^.;|]*\b(untried|untested|not done|not yet|never|absent|no earlier|not found|not been|"
                   r"first time|not tried|unchecked|not checked|new direction)\b[^.;|]*", re.I)
cited = set()
for n in range(68, 88):
    texts = {"row": own.get(n, "")}
    note = LAB / f"wt/velocity/notes/r{n}.md"
    if note.exists():
        texts["note"] = note.read_text()
    print(f"\n=== r{n} (note: {note.exists()})")
    for kind, t in texts.items():
        c = sorted({int(a) for m in CITE.finditer(t) for a in m.groups() if a and int(a) <= 63})
        cited |= set(c)
        if c:
            print(f" {kind} cites: {c}")
            for m in CITE.finditer(t):
                if int(m.group(1)) <= 63:
                    print("   ..", t[max(0, m.start() - 90):m.end() + 60].replace("\n", " "))
        for m in NOVEL.finditer(t):
            print(f" {kind} claim: {m.group(0).strip()[:220]}")
print("\n=== cited rows")
for n in sorted(cited):
    for name, d in (("own", own), ("failures", fail)):
        c = d.get(n, "").split(" | ")
        print(f"r{n} {name}: {c[2][:170] if len(c) > 2 else 'none'}")
