## Advisor-requested checks (scripts/r9_checks.py; `_delegate_from` fallback fixed to read model_config; re-run changed nothing material)
- Prereg caveat: the 8-day source totals were seen before the prereg was written; no per-key share had been computed.
- Unresolved subagent roots: 0.
- Late Opus cost by root source [own, child], $: gui [967, 1718], cron [870, 334], kanban [564, 57], oneshot [51, 15], tui [50, 0].
  64% of gui-root Opus cost is its subagents ($1718 of $2685) = 35% of all late Opus cost: a subagent-default lever (P1), not a per-job one.
- Re-pinning check (late non-Opus children): z0live-research-scientist $33, rsi-hourly $8, quiet-kingdoms-splus-hillclimb $6. Too small to explain
  rsi-hourly 381 -> 127; the drift is mostly run-volume change.
- Daily cron-root share of Opus cost 11-22..11-29: 0.175 0.417 0.340 0.417 0.223 0.267 0.270 0.267 (min 0.175, max 0.417).
- Named cron roots are mostly own-session spend with no children (openpaw-factory $304, limitless-factory $84, fleet-brain $61,
  hermes-factory-engage $53); z0live-research-scientist has $199 of $319 in children. gui/kanban lumps are not per-job targets;
  named cron keys are targets but cap near 0.21.
