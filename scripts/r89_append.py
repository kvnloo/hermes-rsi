"""r89: amend the note, append one ledger row (append only), copy the row into the note. Run once."""
from pathlib import Path

LAB = Path("/Volumes/sandbox/tek/rsi-lab")
note = LAB / "wt/velocity/notes/r89.md"
ledger = LAB / "tracks/velocity/LEDGER.md"

text = note.read_text()
old = "reconstructed; no classification below rests on them."
assert old in text
text = text.replace(old, "reconstructed; r68's class involves r63 and was checked against the file it names, "
                    "tracks/velocity/results/r63_downtime.json\n(exists; values not re-verified).")
add = """
## Amendment after advisor review
- r3-r6 (the pair r88 named): r76's r6 citation resolves to own r6 and is accurate. Own r3's next step asked for a
  label-free state.db outcome on post-cutoff tek/poteto (owner follow-up or reopen); r4 (reopen) and r5/r6 (owner
  redirect) took it up. r77-r83 targets a test-pass label, a different outcome, so r3-r6 do not change that thread.
- r68 -> r69 -> r70: r68's next was "grep ledger for owner redirect/turns-to-verified targets, prereg one on the
  frozen split if absent". The corrupted ledger held failures rows there. On own rows the condition is not met: r3,
  r5, r6, r10, r11, r15 (redirect or correction outcomes), r47 (turns-until-first-verified), and r35 lists
  outcome-as-target as already tried (r3, r10/r11, r15).
- Thread convention (post hoc; the committed rule has none): r79-r81 (parse coverage) and r86-r87 (dup-ask CV
  effect) are UNCHANGED because no own row 1-63 asked about that measure. If related-thread priors are counted
  (r47 for r79-r81, r2/r26 CV for r86-r87), the split is UNCITED_PRIOR 12 and UNCHANGED 3 instead of 7 and 8. The
  other three counts do not move.
"""
row = ("| 89 | 2026-11-30 (utc, date -u read 06:54:55Z) "
       "| none run (null model round, audit): which of rows 68-87 change when read against the repaired rows 1-63 "
       "| 48cf313 rule+extractor, 6874eb3 table, final commit (scripts/r89_*, notes/r89.md); no model change "
       "| no model metric; 20 rows, one non-blind rater: FALSE_PREMISE 1 (r76 'turns-until-verified still untried' vs own r47 proxy DROP), "
       "FOREIGN_CITE 1 (r84 cites failures r41), DUPLICATE 3 (r71 of r2, r72 of r8/r2, r77 of r47), UNCITED_PRIOR 7, UNCHANGED 8 "
       "(12 and 3 if thread priors count, post hoc); no verdict changed; r72 'blocked' is incomplete (r8/r25 unlabelled route, P4); "
       "r68's condition for a new redirect/verified target ('if absent') was not met on own rows; data.db 199 rows at 06:54Z (200 on a later read), fired 25 "
       "| INCONCLUSIVE (null model round; audit; advisor consulted before and after) | 1 "
       "| P13 open (hub dir absent at both default paths), tek holdout unspent; A/B wake unmet: no non-kanban decision row after 11-21; "
       "grep any new prereg against own rows 1-63 first, incl. closed-lane lists in r35/r36; P9 pause stands |\n")
assert row.count(" | ") == 7
before = ledger.read_text()
assert before.endswith("\n") and "\n| 89 |" not in before
with ledger.open("a", encoding="utf-8") as f:
    f.write(row)
note.write_text(text + add + "\n## Ledger row\n\n" + row)
print("appended")
