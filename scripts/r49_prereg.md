# r49 prereg (written before any messages query)
Hypothesis: state.db message timestamps give a usable time-to-done target.
Span = first user message ts to last assistant message ts per session. Sources poteto+tek state.db, mode=ro, not frozen split, no model.
Bar (same as r48): >=100 interactive sessions (source not cron/kanban) with >=2 user messages, and no span bucket (<1m,1-5m,5-30m,30m-2h,>2h) >80%.
Primary = interactive-only; also report all-source and per-source counts.
Fail -> DROP, outcome-target direction closed.
