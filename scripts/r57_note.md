# r57 (2026-11-29 ~22:50Z) gate check, measured null
Trigger "decisions >156 with fired=1" tripped: data.db 163 rows (immutable read, -wal not checkable, lower bound), sum(fired) 22 (was 17).
New 7 rows (ts > 18:16:05Z, which was row 156): all platform=kanban. 5 treat rows (claude-sonnet-5-5) fired 22:16-22:19Z, 5 distinct session ids within 3 min; 2 control (gpt-6.2-sol, 22:19 and 22:30Z).
evidence_present: 0 on all 5 fired rows, 1 on both control rows. fired=1 never occurs in any control row of all 163 (fired is only logged in treat), so "0 fired in control" is how the arm is logged, not a finding.
Quotes (column `quotes`, written in __init__.py from pred["quotes"]) are retrieved past-correction text, not the current prompt: 4 of 5 fired rows share the same leading quote, ae371bca has a different one. So the burst is one retrieval neighbourhood, not 5 independent signals.
Model: in these 7 rows treat=sonnet-5-5, control=gpt-6.2-sol, but across 163 rows model is mixed in both arms (treat has opus, gpt, sonnet), so no fixed arm-model mapping.
Platform split over 163: kanban 103, cli 28, tui 22, gui 4, cron 3, subagent 3, api_server 1 (non-kanban 60).
Follow-ups: query counted poteto state.db user msgs since ts 1795990000 across all sessions: 9, all source=kanban. It did not join to the 5 fired sessions (local-<hash> ids not checked against state.db ids). Rows <20 min old.
Tek post-SNAP user msgs: 37 in 33 sessions (bar 100 over 10 not met).
mtimes are local time (UTC-6): PROPOSALS 16:15 local (= r56 write, 22:15Z), NORTHSTAR 01:14 local, STATUS 16:32 local (round start, no stop).
No A/B metric computed; no 163-row verdict.
Wake rule: >=10 new fired rows across >=5 sessions of which >=3 non-kanban, with an outcome joinable per row; or tek post-SNAP asks >=100 over >=10 sessions; or a Kevin reply. Because 63% of rows are kanban, the A/B is largely a kanban-worker test; owner follow-up is not the right outcome there, a kanban-side outcome (task blocked/reopened/retried) is needed.
