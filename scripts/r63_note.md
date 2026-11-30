# r63 goal-4 lost-hours remeasure (descriptive, no model)
Prereg (stated before run): tools/downtime.py --days 7 on ~/.hermes at 2026-11-30T00Z vs NORTHSTAR 7d baseline to 11-22
(tek approval 20.5 h, poteto 13 h; exit124 tek 88, poteto 64). Bar: change >=2x counts as signal; counts only, no CI.
Result (results/r63_downtime.json): tek approval_timeouts 269 = 134.8 h (baseline 41 timeouts/20.5 h, 6.6x); tek exit124 440 (88, 5x);
tek dropped turns 199 (kanban 110, gui 43, cron 32); pc approval 71 = 35.6 h; poteto 2.5 h (baseline 13 h), exit124 10 (64).
Caveats: windows not matched for activity volume (not per session), hours = timeouts x 0.5 h assumed, baseline was corrected once.
The plugin is not involved: this is the goal-4 level, not a plugin effect.
