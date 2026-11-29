# r16 prereg (committed before the join is run)
Hypothesis: the live hook logs a decision row for most eligible poteto stops (stop = final assistant message with no tool calls,
state.db, ts >= first decision 1795186026), and coverage is flat across days and sources. If coverage is low the P5 units/day
(and r9 power days) are overstated for poteto and any tek rollout needs a coverage check.
Unit: session (primary). Metric: share of sessions with >=1 final stop that have >=1 decision row, by source and by day.
Secondary: stop-level ratio rows/final messages (rough; denominator is a proxy).
Bars: coverage >=0.80 overall = hook is not dropping; flat = no source/day cell with n>=10 sessions differing by >0.30 from overall.
Known gap: join is by session_id; the decision log stores no session source. No labelling calls, no frozen split.
