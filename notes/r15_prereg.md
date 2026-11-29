# r15 prereg (written before first run)
Hypothesis: a train-only history-only T3 gate (3 history features) has higher AUC on the frozen test than the shipped recipe
(base+hist+jepa-nce latent, mean of seeds 0,1,2), by >= +0.02 paired, with sid-cluster bootstrap 95% CI > 0.
Metric: paired AUC difference over all frozen-test turns (harness.json); secondary: recall@10% diff; comparison arms also
"base emb" and "base+hist". 1000 sid-cluster bootstrap reps. Caveat: "history only" was picked as best arm after seeing
test numbers (velocity r2), so selection on test is possible; KEEP needs bar AND CI>0, otherwise DROP/INCONCLUSIVE.
Why tokens: gate precision sets fires per catch (r7: ~3.3 extra calls per fire).
Shipped bundle untouched; no hermes calls.
