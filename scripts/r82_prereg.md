# r82 prereg: P9 live-A/B feasibility gate (descriptive, outside harness.json)

Why: replication of the r81 key-add effect needs >=60 disjoint failure pairs. Count (r82_count.py, counts only, no key-add rates viewed):
35 pairs in the post-cut window (ts > toolfail_split until), so replication is skipped as underpowered. Instead: can P9
("rerun with explicit timeout, or background+notify" nudge on terminal tool_timeout) be A/B tested live in reasonable time?

Data: r82_rows.jsonl.gz (state.db ro, all 3 profiles, ts > 1795937447, extracted with toolfail.extract; full args).
Events: every terminal tool_timeout row (not only first per session). Outcome per event: L = seconds from the timed-out call to the next row of the
same session (call row ts difference), capped at 3600 s; events with no later row in the session are dropped and counted.
Effect assumed: nudge cuts mean L by 30% (delta = 0.3 * mean L). Two-arm, alpha 0.05 two-sided, power 0.80,
n_per_arm = 2*(1.96+0.84)^2 * var(L) / delta^2 (var from the same events; a bootstrap over sessions gives a CI on days needed).
Days needed = 2 * n_per_arm / (events per day, whole window length from first to last row, all profiles pooled).
Randomisation unit would be the event (call-level), so no session clustering correction in the headline; reported as limit.

Bars (set before running):
- KEEP (P9 A/B is feasible): days needed <= 28 for the pooled three profiles.
- DROP (not feasible): days needed >= 90.
- else INCONCLUSIVE.
Also report: events/day per profile, mean/median/sd L, share capped, dropped events, and days needed for tek alone.
Nothing here measures whether the nudge works; it only gates a live test.
