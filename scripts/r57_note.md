# r57 (2026-11-29T22:40Z) gate check, measured null
Trigger "decisions >156 with fired=1" tripped: data.db 163 rows (immutable read, -wal not checkable, lower bound), sum(fired) 22 (was 17).
New 7 rows (ts > 18:16:05Z): all platform=kanban; 5 treat rows fired in 22:16-22:19Z (claude-sonnet-5-5), 2 control (gpt-6.2-sol, 22:19 and 22:30Z).
Arm split 5 treat / 2 control; fired 5/5 treat, 0/2 control. Quotes are the same owner message copied across kanban worker tasks: one burst, not 5 independent owner turns.
Confound: treat rows are claude-sonnet-5-5 and control rows gpt-6.2-sol, so arm is not independent of model here.
Owner follow-ups: none usable. poteto state.db user msgs since ts 1795990000: 9, all source=kanban (not owner). Rows are under 20 min old.
Tek post-SNAP user msgs: 37 in 33 sessions (bar 100 over 10 not met). mtimes: PROPOSALS 16:15, NORTHSTAR 01:14, STATUS 16:32 (round 57 start, no stop).
No A/B metric computed; no 163-row verdict.
New wake rule: >=10 new fired rows from >=5 non-kanban (owner) sessions with an owner follow-up on >=5; or tek post-SNAP asks >=100 over >=10 sessions; or a Kevin reply.
