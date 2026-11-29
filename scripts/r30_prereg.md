# R30 PREREG (committed before the script exists; clock-read 2026-11-29 ~14:45Z)
Hypothesis: r19's probe was trained on in-sample train latents (predictor fit on those rows) but scored on
out-of-sample test latents. A probe trained on CROSS-FITTED train latents (5-fold session-grouped, predictor refit
per fold, seeds 0,1,2) beats the shipped nearest-centroid readout on T2 top-1 (baseline 0.320, n=219, 138 sessions).
Recipe = r19 (jepa-mse, modes = KMeans(10) on train bank next-embeddings, features unit(latent), C by 5-fold
session-grouped CV on the train bank among {0.1,1,10,100}, one setting evaluated on test; no test sweep; no variants).
Test latents come from the full-train predictor (as shipped). Metric: T2 top1 mean over 3 seeds, paired vs centroid.
CI: session bootstrap 1000 of paired diff. Bar: diff >= +0.05 AND CI lower > 0 -> KEEP.
Abort if baseline does not reproduce 0.320 +-0.002. CI half-width ~0.043 (r19), so any diff < ~+0.045 is INCONCLUSIVE.
Report-only: r19 in-sample probe (0.358), majority-class. No labels spent.
