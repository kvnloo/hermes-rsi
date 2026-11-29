# r49 prereg (written before fitting; only marginals seen: tool count non-degenerate, reply chars capped 1500 and 68% of test at cap -> reply chars DROPPED as target)
Hypothesis: ask-only features rank test asks by tool count (proxy cost, unvalidated vs real tokens) better than ask length.
Target: positive = len(tools) >= 38 (test-split p90; ~70 pos). Fit on hermes train turns, target log1p(tool count) (test is all hermes).
Baseline: ridge on log1p(ask chars). Variant: ridge on cached MiniLM ask embedding (emb.npz 'ask', matched by key, no download) + log1p(ask chars). Ridge alpha by 5-fold CV on train only.
Metric: AUC on test (primary), recall@10% secondary. Paired bootstrap (2000) of variant-baseline AUC.
KEEP: AUC delta >= +0.05 AND 95% CI lower > 0, also on test subset deduped vs train asks (verbatim share 5.2%). Else DROP/INCONCLUSIVE.
Claim limit: predicts tool-count proxy only; no savings number, no routing proposal.
