# R26 prereg (written and committed before the script exists)
Hypothesis: non-text structured turn features (log len ask/reply, n tools, reply-tail cues: ends with '?', error words,
done/verified words; agent; hour; gap to previous turn start in session; session turn index) + the shipped history
features, fit with HistGradientBoosting on train only (frozen split, harness.json), beat the shipped T3 gate
(base+history LR, class_weight balanced, C=0.3, as r2) on test AUC.
Metric: T3 AUC on the frozen test set (n=647, 219 positives). Primary arm: HGB(structured+hist).
Secondary, not decisive: LR(structured+hist).
Bar: dAUC >= +0.04 AND paired session-cluster bootstrap (1000 reps) 95% CI lower > 0.
Baseline must reproduce 0.552 +/- 0.005, else the run is void.
Features use ask/reply/tools/started/sid/agent only, never `next`.
Verdict: KEEP if bar met; DROP if CI includes 0 and point < +0.04; INCONCLUSIVE otherwise.
