# r16: hook logging coverage on poteto (prereg: r16_prereg.md)

Scripts: r16_coverage.py (prereg), r16b_coverage_edit.py and r16c_units_edit.py (POST HOC, written after seeing 0.203).
Disclosure: per-day row and final-message counts were on screen before the prereg was written.

## Primary (prereg denominator: any session with a no-tool-call final assistant message)
Sessions 641, with a decision row 130, coverage 0.203 (bar 0.80: FAIL). Kanban 0.168, subagent 0.115, api_server 0.125, oneshot 0.562.

## Why the denominator was wrong (read from Hermes source, agent/turn_stop_gates.py:62)
`if _edited and has_hook("pre_verify") and attempt < ...` : pre_verify is dispatched only after file mutations.
Consistent with the log: 152/152 rows have n_changed>0.

## Post hoc: sessions with patch/write_file and a final message
129/144 covered = 0.896 (exact CI 0.834..0.940; optimistic, 12 of 15 misses are on 2026-11-21, 407 sessions that day).
Kanban 91/104 = 0.875, oneshot 27/27, gui 5/5, subagent 3/5. Uncovered 15 not classified (no ordering check of final vs last edit;
no check of sidecar-down windows, `pred is None` returns silently without a row). One decision session has no patch/write_file call
(edit via another tool), so the denominator is slightly low. Session-level coverage does not bound per-turn drops. WAL not checked.

## Consequence for P5 (r9/r13 power): the tek A/B only randomises edit turns
r9/r13 units (clean, not steer, tek/pc; r6_turns.jsonl): 1311 units, 241 with patch/write_file = 0.184 (tek 240/1285 = 0.187).
On the exact set r9 rated (evidence-missing with a next human ask): 52 of 238 are edit units = 0.218; sessions with an edit 132/493 = 0.27.
So the hook can act on only ~22% of the units the 79-92 day / ~2200-unit stop rule counted. No new days figure: the power analysis
was not re-run on edit units (evidence_present is relative to the last edit, and the redirect base rate on edit turns may differ).
r5 had an edit-only filter (r5_checks.py:20); r6_common.load_units dropped it and r9/r13 inherited that; not checked whether deliberate.
Poteto edit sessions since Nov 23: 21 over 7 days, about 3/day. Exact CI upper bound 0.941.
