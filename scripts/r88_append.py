"""r88: plain append of this round's ledger row, note and proposal P14."""
from pathlib import Path

LAB = Path("/Volumes/sandbox/tek/rsi-lab")
row = ("| 88 | 2026-11-30 (utc, date -u read 06:48:33Z) | none run (null model round): ledger repair after finding this ledger held the failures track's rows "
       "| 15fc510 backup+checker, 4744b7f snapshot, final commit (scripts/ledger_check.py, r88_*, notes/r88.md); no model change "
       "| integrity, not a model metric: 168 row lines/2 headers with rounds 1-63 all copied from failures (126 lines) -> 87 rows/1 header, 83 verbatim own rows + 4 rebuilt from notes (rounds 60-63), 0 copied; checker ok False -> True. "
       "Cause: the r67 'restore' used c43f7bc, a commit only on exp/failures; origin of the duplicate second table not determined. Rounds 68-87 ran with failures rows as their rounds 1-63; "
       "r71 (text TF-IDF vs T3 gate, DROP) overlaps own r2 (same question, DROP 0.552 -> 0.538) "
       "| REPAIRED (null round for the plugin; advisor consulted before the repair and before apply) | 1 "
       "| run scripts/ledger_check.py before and after every append; never cp or git show over the ledger; r89: reread rows 1-63 and list which r68-r87 conclusions (r70/r71 vs r2, r75-r83 target search vs r3-r6) change; P13 still blocks the forward test |\n")
ledger = LAB / "tracks/velocity/LEDGER.md"
assert ledger.read_text().endswith("\n")
with ledger.open("a", encoding="utf-8") as f:
    f.write(row)
(LAB / "wt/velocity/notes/r88.md").write_text(
    "# r88 note: velocity ledger repair\n\n"
    "Sources: rows 1-58 from git 611dba0:LEDGER.md (agrees with e810807, 63e65c3, r59 and r41 copies), row 59 from "
    "scripts/r59_ledger_copy.md, rows 64-87 from the second table of the corrupted file (equal to 539a9ba for 64-82 and to the first table). "
    "Rows 60-63 were found in no copy searched (the lab-wide grep timed out, so not exhaustive) and are rebuilt from notes and round results.\n"
    "Pre-change file: scripts/r88_ledger_before.md. Undo: copy it back over tracks/velocity/LEDGER.md.\n"
    "Checker limits: it does not detect rows dropped from the tail; rows without a resolvable commit sha are only checked "
    "against the other tracks' current rows.\n\n## Ledger row\n\n" + row)
with (LAB / "tracks/velocity/PROPOSALS.md").open("a", encoding="utf-8") as f:
    f.write("\n## P14 (r88): guard lane ledgers in the loop\n"
            "- What: after each round, loop.sh checks each track ledger (one header, rounds in order, no row copied from another track) and reports a failure on the round card.\n"
            "- Evidence: r88: velocity rounds 1-63 were failures rows from the r67 restore until r88; no round reported it as foreign rows (r88_ledger_before.md).\n"
            "- Risk: low (read-only check; wt/velocity/scripts/ledger_check.py is velocity-specific and needs a track argument first). Undo: remove the call.\n")
print("ok")
