# r19: logistic probe readout for T2 (prereg scripts/r19_prereg.md)
Baseline nearest-centroid 0.3196 (reproduced, n=219, 138 sessions).
Primary (probe on predicted latent, C=1 chosen by session-grouped CV on train in all 3 seeds): top1 0.358, diff +0.038, session-bootstrap CI -0.005..+0.082. Bar (+0.05, CI>0) NOT met.
Secondary: probe on raw input embedding (no predictor) 0.338, diff +0.018 (CI -0.042..+0.071); majority-class top1 0.183 (centroid and probe are above it); train CV acc 0.335 latent vs 0.285 raw.
Verdict: INCONCLUSIVE leaning DROP: positive point estimate, CI includes 0 and misses the bar; not a serve.py proposal. Probe trained on in-sample predicted latents (train JEPA fit on same turns).
Live decisions log (data.db) unreadable this round (sqlite error 14, sandbox denies listing), not re-audited; last known 152 rows (r18).
