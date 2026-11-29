# r49 prereg (written before any messages query)
Hypothesis: state.db message timestamps give a usable time-to-done target.
Span = first user message ts to last assistant message ts per session. Sources poteto+tek state.db, mode=ro, not frozen split, no model.
Bar (same as r48): >=100 interactive sessions (source not cron/kanban) with >=2 user messages, and no span bucket (<1m,1-5m,5-30m,30m-2h,>2h) >80%.
Primary = interactive-only; also report all-source and per-source counts.
Fail -> DROP, outcome-target direction closed.

## Result (r49_final.py, output scripts/r49_span_out.txt)
Prereg filter, injection-filtered+deduped owner msgs: pooled n=391, max bucket 0.376 (PASS); tek n=364, 0.379; poteto n=27 (<100, fails alone). Raw: pooled 439 / 0.355.
Post hoc strict (gui/tui/desktop/local, excludes 182 tek subagent sessions): tek clean n=190, max 0.626 (PASS).
Caveat: span is wall-clock incl. idle gaps (strict tek median 3.6h); spread only, NOT validated as time-to-done. Pass is a tek result.
