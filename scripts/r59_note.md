# r59 note
By-arm (ITT) kanban re-dispatch, poteto only (arms exist only there; not comparable to r4's pooled tek+poteto 34 events).
105 kanban decision rows -> 59 dropped (task has >10 sessions, counted after assignment), 15 dropped (last 24h) -> 31 units / 31 tasks.
treat 1/17 (0.059), control 1/14 (0.071), RD -0.013, task-bootstrap CI -0.20..+0.16 (rules nothing out). 2 events vs bar 100: INCONCLUSIVE.
Re-dispatch searched in poteto state.db only; no clean-end filter; off frozen split; no model, no labels; data.db immutable read, -wal unchecked.
results/r59_itt.json is the script's stdout. r4 strata: tek-only 26 of 34 events (5/29 + 21/73), so outcome power exists where no arm exists.
Gate: data.db 165 rows, fired 22, post-SNAP rows 9 all kanban (4 control, 5 treat); tek post-SNAP user msgs 59/44 sessions unfiltered upper bound (bar 100/10 unmet).
Old r58 wake clause (kanban rows above 103) is obsolete: ~50x volume needed (rough extrapolation from 2 events).
