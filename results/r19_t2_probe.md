# r19: logistic probe readout for T2 (prereg scripts/r19_prereg.md)
Baseline nearest-centroid 0.3196 (reproduced, n=219, 138 sessions).
Primary (probe on predicted latent, C=1 chosen by session-grouped CV on train in all 3 seeds): top1 0.358, diff +0.038, session-bootstrap CI -0.005..+0.082. Bar (+0.05, CI>0) NOT met; CI contains both 0 and the bar.
Secondary: probe on predictor input d.base (no predictor) 0.338, diff +0.018 (CI -0.042..+0.071); majority-class top1 0.183 (centroid and probe are above it). Latent vs input probe: no paired CI computed, so predictor contribution is not established. (Train CV accuracies are biased toward the latent arm, in-sample JEPA fits; not used as evidence.)
Verdict: INCONCLUSIVE. No serve.py proposal. CI half-width ~0.043 on this split, so readout changes under ~+0.045 cannot be resolved. Probe trained on in-sample predicted latents.
Live decisions log (data.db) unreadable this round (sqlite error 14), not re-audited; last known 152 rows (r18).
