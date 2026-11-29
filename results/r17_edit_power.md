# r17: P5 days-to-power on edit-only units (prereg: r17_prereg.md; not on the frozen split)

Script scripts/r17_edit_power.py, outputs r17_edit_power_r6b.json (primary) and r17_edit_power.json (r6_turns sensitivity).
Deviation: prereg named r6_turns.jsonl; r9 actually used r6b_turns.jsonl. r6b reproduces r9 (191 units, 21.22/day); r6 does not (166, 18.44/day).

| set (r6b, kind lookup) | units | units/day | sessions/day | red events | p1 (CI) | days point | days over p1 CI |
|---|---|---|---|---|---|---|---|
| all units (r9 repro) | 191 | 21.22 | 8.67 | 48 | 0.251 (0.191-0.319) | 89 | 70-107 |
| edit only (primary) | 60 | 6.67 | 4.0 | 13 | 0.217 (0.121-0.342) | 220 | 119-312 |
| edit only, kind run | 61 | 6.78 | 4.11 | 13 | 0.213 | 212 | 114-302 |
| edit only, rel 38% MDE | 60 | 6.67 | 4.0 | 13 | 0.217 | 333 | 181-661 |
| edit only on r6 file | 42 | 5.25 | 3.25 | 7 | 0.167 (0.070-0.314) | 215 | 69-370 |

Attenuation fixed 0.593, ICC 0.066 (measured edit ICC 0.124, unreliable at n=60), absolute MDE 0.10. r13 2200/1950 scaling: edit-only 248 days.
Verdict band: point estimate 212-220 days (>180), and the lower CI end (119, driven by a low p1 which is also the noisiest input) never reaches 60.
Under the preregistered band P5 as designed (edit turns only, surrogate redirect outcome) is withdrawn. Caveat: 13 red events, one data window of 8 usable days.
Repro: r16 counts reproduce on r6 file (238/52, 241/1311).
Next: use the P1 draft-vs-final outcome (r12), which needs no next ask.
