"""r90 fix after advisor review: cite the commit, widen the resume rule, drop the unsupported 'replaced' claim."""
from pathlib import Path

LAB = Path("/Volumes/sandbox/tek/rsi-lab")
ledger = LAB / "tracks/velocity/LEDGER.md"
prop = LAB / "tracks/velocity/PROPOSALS.md"
note = LAB / "wt/velocity/notes/r90.md"


def swap(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


edits = [
    ("scripts/r90_gate.py, r90_count.py, r90_append.py, notes/r90.md, final commit; no model change",
     "71997e8 (scripts committed after the counts were read), fix commit (scripts/r90_*, notes/r90.md); no model change"),
    ("tek forward-test primary 57 asks / 9 sessions", "tek forward-test primary (own re-count) 57 asks / 9 sessions"),
    ("passed on the all-source count 386/92 but not on primary, and r66/r87 gates replace it",
     "met on the all-source count 386/92 and not on primary 57/9"),
    ("| pause velocity (P9 addendum): resume when the encoder loads offline (P13) AND primary >=490/55 "
     "(linear guess from one 10 h window: about 3 more days); holdout unspent |",
     "| pause velocity (P9 addendum): resume on forward test runnable (P13 encoder AND primary >=490/55), OR >=10 new fired "
     "rows since r57 over >=5 sessions incl >=3 non-kanban, OR a non-kanban fire with a later owner msg, OR a Kevin reply; "
     "kanban re-dispatch outcome was underpowered (r59); holdout unspent |"),
]
lines = ledger.read_text().split("\n")
idx = [i for i, s in enumerate(lines) if s.startswith("| 90 |")]
assert len(idx) == 1
row = lines[idx[0]]
for old, new in edits:
    row = swap(row, old, new)
assert row.count(" | ") == 7
lines[idx[0]] = row

p = prop.read_text()
a = p.index("## P9 addendum (r90)")
assert "\n## " not in p[a + 5:]
body = p[a:]
body = swap(body, """- What: stop scheduling velocity rounds. Resume when both hold: (a) all-MiniLM-L6-v2 loads offline (P13), (b) tek
  primary asks >=490 and sessions >=55 (scripts/r90_count.py).
""", """- What: stop scheduling velocity rounds. Resume on any one of: (a) the forward test is runnable: all-MiniLM-L6-v2
  loads offline (P13) and tek primary asks >=490 over >=55 sessions; (b) >=10 new fired decisions since r57 over >=5
  sessions, >=3 of them non-kanban; (c) a non-kanban fire with a later owner message (r84); (d) a Kevin reply.
""")
body = swap(body, """10.4 h after SNAP; 3 new fired decisions since r57 (bar 10). ETA about 3 more days is a linear guess from that one
  window, not a forecast.
""", """10.4 h after SNAP (own re-count, wt scripts/r90_count.py); 3 new fired decisions since r57 (bar 10).
""")

n = note.read_text()
head = n[: n.index("## Ledger row")]
head += """## Fix after advisor review
Resume rule widened to include the standing wakes; row cites 71997e8; the claim that r66/r87 replace r57's tek clause
is removed (r66 not read; r89 calls the gates separate). The 57/9 count is r90's own re-count, not r87_run.py's gate
(not opened). r59 tabulated the kanban re-dispatch outcome: underpowered (2 events, bar 100).

"""
prop.write_text(p[:a] + body)
ledger.write_text("\n".join(lines))
note.write_text(head + "## Ledger row\n\n" + row + "\n")
print("fixed")
