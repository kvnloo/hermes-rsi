# r14 prereg (written before running)
Hypothesis: with gate, world model, bank and modes fit on TRAIN ONLY (frozen split from harness.json via H.load, same recipe
as artifacts.export for arm jepa-nce+hist, no LLM guidance call), top-50% thinning of would-fire hermes test turns by p gives
fewer fires per labelled catch than random thinning. Live predict passes real session history (__init__.py history list), so
replay uses real prior-ask history features (harness path), not history=[] as r13 did.
Metric: fires/catch, V (top-50% by p) vs random thinning's exact expectation A_f/A_c; rel = (V_f/V_c)/(A_f/A_c)-1;
sid-cluster bootstrap 1000 (report resamples dropped by V_c==0). Seeds 0,1,2; seed 0 primary; sign must hold on all three.
Evidence kind per train mode: nearest shipped mode centre (primary; print map+cosines). Leak-free sensitivity: all modes "run".
Validity gate (harness path): train-only gate AUC on all test turns must match report.json "base + history + jepa latent"
(0.5413) within +-0.005 for seed 0; failure -> INCONCLUSIVE, stop, do not loosen. Hermes replay-path AUC reported only.
KEEP: rel <= -0.15 AND cluster CI upper < 0 AND catches retained >= 0.5 AND model top half catches > edit-only
(edit-expected under random tie-break) with median model-minus-edit > 0, in primary mapped run, sign holding on 3 seeds.
DROP: CI includes 0 or point > -0.05. Edit-only >= model with thinning working: INCONCLUSIVE (thinning works, model not needed).
