# r57 prereg (written before the per-class count)
Class: tool-loop warning "[Tool loop warning: same_tool_failure_warning; count=N; <tool> has failed N times this turn" appended to a role='tool' row (a warning, not a hard stop; not assistant text).
Event = one such tool row. Window end = 2026-11-29 22:40Z. Stores: tek, poteto, pc state.db, mode=ro (-wal lower bound).
Metrics: events, distinct sessions, per profile x tool; first-error signature (error text before the warning, digits/paths normalised) top clusters per tool.
Bar (r24 convention, sizing only): a cluster is worth a pre_tool_call nudge if >= 30 events in >= 10 sessions. Verdict INCONCLUSIVE (sizing), not KEEP/DROP.
Prior coverage: r1-r56 notes never counted this class (r55/r56 mention it in passing).
