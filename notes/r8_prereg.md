# Round 8 prereg (committed before any test outcome is read)
Free check done: interactive sources (gui 209, tui 186, local ~70 sessions) are ALL claude-opus-5-5 in state.db; Sonnet/Haiku only in subagent/cron/oneshot.
Labelled turns end 2026-11-18T08:36Z, state.db starts 11-18T19:40Z: no join. "Cheaper model finishes uncorrected" is unidentifiable from observation (needs P1).
Hypothesis: an ASK-ONLY classifier (MiniLM ask embedding + log ask length + agent one-hot; no reply/next) selects a routable subset of asks whose owner-correction rate stays at/below a ceiling, covering a material token-weighted share.
Frozen split: harness.json cutoff. fit = first 75% of train by start time; cal = last 25% of train; test = >= cutoff.
Ceiling C = train base correction rate (routing must not raise correction above the average ask).
Rule: rank asks by LR p(correction) ascending; threshold = largest routable share s.t. cal correction rate <= C (chosen on cal only, min 20 asks). Model stays fit-only.
Metric: test token-weighted routable share (weight = reply chars, spend proxy) and test correction rate within routable set; session-cluster bootstrap 95% CI (2000).
Baseline at same routable count: ask-length-only ranker (shortest asks); test base rate as the random-subset reference.
Verdict: KEEP if token-weighted share >= 0.20 AND routable corr upper CI <= C+0.03 AND (routable corr - test base) CI excludes 0 on the low side. DROP if token share < 0.10 or routable corr > C. Else INCONCLUSIVE.
Caveat: low correction != cheaper-model-safe; the result is an upper bound on routable share, not a savings claim.
