# r63 goal-4 lost-hours remeasure (descriptive, no prereg, no model, no plugin)
No prereg: bar and framing chosen after seeing numbers. Compares tek approval-timeout tool errors (downtime.py exact pattern,
1804 s each, so 269 = 134.8 h) in two 7-day windows. Script: r63_win.py (run with python3 -I, mode=ro).
Baseline reproduced: window to 2026-11-22 08:55 -06:00 gives 39 timeouts (NORTHSTAR said 41), by source subagent 15, gui 12, kanban 10 (NORTHSTAR 15/14/10): comparison valid.
New window (7 d to 2026-11-30T00:05Z): 269 timeouts, 134.8 h. Five rows checked: real tool errors (BLOCKED: Command timed out without user response).
Denominator: tool rows 18151 -> 202114 (11x), sessions 468 -> 4752 (10x). Timeouts per 1k tool rows 2.15 -> 1.33 (rate down ~38%, no CI).
So absolute lost hours up 6.9x (20 h -> 135 h) but it is activity growth; the per-call rate did not rise. By source: gui 12 -> 126, subagent 15 -> 88, kanban 10 -> 42.
Other (downtime.py, not rate-adjusted): tek exit124 440 (88), dropped turns 199 (kanban 110, gui 43, cron 32), pc approval 71 = 35.6 h, poteto 2.5 h.
Caveats: tool-row volume may include cron/kanban machine load, sessions count not comparable, per-day counts vary 22-59.
Gate: data.db 167 rows, fired 22 (mode=ro, WAL included); tek post-SNAP asks 72 in 45 sessions (bar 100/10 unmet, arrival ~4/h since 22:56Z).
