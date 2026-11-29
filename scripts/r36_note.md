# r36 null round (2026-11-29, date -u)
No experiment. Advisor asked whether A/B outcome effect (r1), hook coverage (r16), power/MDE (r9, r13, r17) were open: all closed in LEDGER rows 1-23.
Live data.db: 152 rows, same as r34/r35. Last row 2026-11-29 08:06Z (decoded from ts 1795939599). Rows/day: 11-20 48, 11-21 77, 11-22 8, 11-23 5, 11-24 7, 11-25 2, 11-26 2, 11-28 1, 11-29 2 (about 3/day since 11-22; 2 or fewer since 11-25).
Reason: the hook fires only after file edits (turn_stop_gates.py:62, r16), so volume tracks poteto edit turns, which fell.
At this rate the live poteto log cannot reach any new-evidence gate during the loop. The track is data-blocked until Kevin acts on P1/P5/P6.
