# r70 prereg (written before the run)
Hypothesis: in non-cron tek sessions, cache re-pay after long tool_timeout waits (call-to-result >= 300 s, r18's TTL) is a material share of tek cache-write tokens.
Metric: UB = sum over such waits of the session's mean prompt tokens per API call ((cache_read+cache_write+input)/api_call_count), divided by total cache_write_tokens of non-cron tek sessions. Variant: only cache_write/api_call per wait.
Bar: UB share >= 0.05 -> worth a per-call prereg / PROPOSAL lead; else DROP.
Caveats: descriptive session-level upper bound on state.db (ro), not baseline-vs-variant on harness.json; cache tokens are not correction evidence; goal 3 unmeasured; TTL 300 s assumed as r18.
