# r69 prereg (written before run)
H: turn length (n tool calls, a time-to-done proxy) is predictable from ask text. Target: long turn = tools>=P75 of train rows.
Split: harness.json cutoff 2026-11-13T00:14:42Z (train < cutoff, test >= cutoff). Model: char TF-IDF + agent one-hot -> LR, fit on train only, no tuning.
Baseline: per-agent prior (train long-rate per agent). Metric: test ROC AUC, bootstrap 95% CI over sessions (sid) 500x.
Bar: LR AUC - prior AUC >= 0.05 and CI lower > 0. KEEP if met, else DROP. Ranking only; no deploy claim.
