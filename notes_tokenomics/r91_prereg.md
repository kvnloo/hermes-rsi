# Prereg (written r91, NOT run): kanban-only forward arm check of r7

Written after reading only a count of new units (about 35, with an approximate cutoff). No new unit's outcome was read.

- Script: scripts/r91_kanban_itt.py, committed with this file.
- Unit: session whose first decisions row has platform=kanban and ts > 2026-11-30T01:04:16Z (r90 run_utc minus 6 h),
  at least 6 h old at run time, joined to a tek, poteto or pc state.db. Arm = arm of the first row.
- Single look: run once, at the first check where eligible units >= 107. Earlier checks use `--count` only.
- Metric: assistant messages after the first decision, treat mean minus control mean; 5000 bootstrap draws, seed 91,
  95% percentile interval (r90 method).
- Expected effect: 6.75 x (fired share of the new kanban treat units), printed.
- Verdict, in order: CI half-width > expected -> INCONCLUSIVE (power gate); CI low > 0 -> KEEP (more calls in treat,
  direction of r7); CI high < expected -> DROP; else INCONCLUSIVE. If expected is 0 -> INCONCLUSIVE.
- Reading: KEEP means treat is above control, not that the size equals r7. Calls are not tokens; goal 3 unmeasured.
  Not harness.json.
