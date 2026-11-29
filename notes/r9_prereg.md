# r9 prereg (written before any cost share computed)
Hypothesis: a small set of recurring automated roots (cron job name = title prefix before " · "), with child subagent
spend rolled up to the root via parent_session_id / origin _delegate_from, carries stable Opus spend, so a pin-target
list mined on the early half predicts late-half spend. tek state.db, claude-opus-5-5* sessions, window = last 7 days,
split at the cost-weighted median started_at. Eligible key: >=3 distinct UTC days in the early half.
Metric: late-half share of tek Opus notional cost (estimated_cost_usd) held by the top K=10 early-half eligible keys.
Baseline: oracle late top-K (ceiling); source-level grouping = a handful of buckets.
KEEP >=0.30; DROP <0.15; else INCONCLUSIVE. Also report token-weighted share, automated-root (cron/kanban) vs gui-root
split. Concentration only; no savings claim, no quality claim.
