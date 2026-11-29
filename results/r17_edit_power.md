# r17: P5 days-to-power on edit-only units (prereg: r17_prereg.md; not on the frozen split)

Script scripts/r17_edit_power.py; outputs r17_edit_power_r6b.json (primary) and r17_edit_power.json (r6_turns sensitivity).
Process disclosure: the prereg was committed together with the results (written before the run, not committed before it).
Deviation: the prereg named r6_turns.jsonl; the repro gate against r9 failed on it (166 units, 101 days vs r9's 191, 79-92), so I switched to
r6b_turns.jsonl, which r9 actually used and which reproduces r9 (191 units, 21.22/day, 89 days with measured p1 0.251 instead of the hard-coded 0.26).

| set (kind lookup unless noted) | units | units/day | sessions/day | red events | p1 (exact CI) | days, point | days, 7-day window | days over p1 CI | r13-scaled |
|---|---|---|---|---|---|---|---|---|---|
| r6b all units (r9 repro) | 191 | 21.22 | 8.67 | 48 | 0.251 (0.191-0.319) | 89 | 76 | 70-107 | 101 |
| r6b edit only (primary) | 60 | 6.67 | 4.0 | 13 | 0.217 (0.121-0.342) | 220 | 180 | 119-312 | 248 |
| r6b edit only, kind run | 61 | 6.78 | 4.11 | 13 | 0.213 | 212 | 177 | 114-302 | 240 |
| r6b edit only, rel 38% MDE | 60 | 6.67 | 4.0 | 13 | 0.217 | 333 | 272 | 181-661 | 375 |
| r6 edit only (sensitivity; usable days built from edit units, 8 vs 9) | 42 | 5.25 | 3.25 | 7 | 0.167 (0.070-0.314) | 215 | 197 | 69-370 | 242 |

Fixed: attenuation 0.593, ICC 0.066 (measured edit ICC 0.124, unreliable at 60 units), absolute MDE 0.10. Usable days: 9 for r6b.

Verdict: point estimates 212-220 days (window 177-180, r13-scaled 240-248) are above the 180-day band edge, though the 7-day-window figure sits on the edge, so the call rests on the point
estimates and is not robust to a few more events. P5 as designed (edit-only, surrogate redirect outcome) is withdrawn under the preregistered band.
The 119-day low corner comes from p1 = 0.121, which is below the surrogate false-positive rate (1 - spec 0.862 = 0.138); a 0.10 absolute cut is not available there, so it is not an optimistic scenario.
Caveats: 13 events, one 9-day window, edit flag = patch/write_file (r16 found 1 of 130 decision sessions edited via another tool, too few to move 220 under 180); relies on r9 attenuation.
Also corrects r16: its 52/238 = 0.22 edit share used r6_turns; on r6b (r9's file) it is 71/264 = 0.27 (60/191 on usable days).
Next: P1 draft-vs-final outcome logged in both arms (r12), needs no next human ask.
