# r36 null round (2026-11-29, date -u)
No experiment. Advisor asked whether A/B outcome effect (r1), hook coverage (r16), power/MDE (r9, r13, r17) were open.
- A/B outcome: attempted and unmeasurable (r1: 0/49 human follow-ups in both arms), not an effect with a CI. Outcome logging is P1.
- Coverage: r16 post hoc says edit-session coverage 129/144 = 0.896, and the hook fires only after file edits (turn_stop_gates.py:62). r16 also says poteto edit sessions were about 3/day from Nov 23 (21 in 7 days) and 407 sessions on 11-21. It has no per-period coverage-ratio split for 11-20..21 vs 11-22 on, so "traffic fell, not the hook" is supported by that count, not by a ratio. That split stays unmeasured.
- Power: r9/r13/r17 closed.
Live data.db: 152 rows, same as r34/r35. Last row 2026-11-29 08:06Z (ts 1795939599). Rows/day: 11-20 48, 11-21 77, then 8, 5, 7, 2, 2, 0, 1, 2 (27 rows over 8 days since 11-22).
At this rate the live poteto log cannot reach any new-evidence gate during the loop. The track is data-blocked until Kevin acts on P1/P5/P6.
