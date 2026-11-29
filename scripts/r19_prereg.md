# R19 PREREG (committed before any variant run)
Hypothesis: a multinomial logistic-regression probe (predicted latent -> KMeans failure mode, trained on train-split
corrections) beats the shipped nearest-centroid readout on T2 top-1 (baseline 0.320, n=219, 138 sessions).
Setup: frozen split (harness.json), recipe = r18 (jepa-mse seeds 0,1,2, modes = KMeans(10) on train bank next-embeddings).
Primary: features = unit(predicted latent), C chosen by 5-fold session-grouped CV on train bank only from {0.1,1,10,100};
one setting then evaluated on test. No test sweep. Metric: T2 top1 averaged over 3 seeds, paired vs centroid.
CI: session bootstrap 1000 of paired diff. Bar: diff >= +0.05 and CI lower > 0 -> KEEP. Baseline must reproduce 0.320 +-0.002 else abort.
Secondary (reported only): majority-class top1 on test; same probe on raw input embedding d.base (no predictor).
