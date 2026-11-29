# r18 prereg (written before any outcome number; orientation only: token_count is NULL on all cron msgs, so prefix sizes are estimated as chars/3.5)
Hypothesis: within-session TTL rewrites (assistant->assistant gap > TTL, rewriting the whole prefix at that point) are >=15% of late-half tek cron Opus cache_write tokens.
Population: sessions source=cron, model=claude-opus-5-5, started_at>=1795336911.9 (r17 filter), late half by median start. NOT harness.json split.
Reconstruction per session: cold = est(system_prompt)+est(tools unknown, fitted as single constant C0 = median over sessions of residual, reported) ; floor = sum est(msg content+tool_calls) after first call; ttl = sum over gaps>TTL of cumulative prefix est at that gap (+C0).
TTL primary 300 s; secondary 3600 s. Primary metric: ttl/actual_cw summed over late-half sessions.
Validity gate: reconstructed total (cold+floor+ttl) within 20% of actual aggregate cw AND per-session Spearman >=0.6; else INCONCLUSIVE, no share claimed.
Secondary: cold share; fraction of runs whose same-title predecessor started within 300 s/3600 s of previous end (same system_prompt_hash). Costs notional (subscription), cw total is estimator input not billing.
Verdict: KEEP if gate passes and share>=0.15; DROP if gate passes and <0.15; else INCONCLUSIVE.
