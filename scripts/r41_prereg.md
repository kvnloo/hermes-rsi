# r41 prereg (written before run; counts only seen so far: r41_count.py)
Hypothesis (N211, goal 3): a bank of ALL pre-cutoff hermes corrections (Aug..cutoff) recalls more post-cutoff hermes corrections than a bank of only the last 14 pre-cutoff days (started >= 2026-10-30).
Data: work/failures turns.jsonl + labels.json + emb.npz (no new embeddings, no labeling). Cutoff 2026-11-13T00:14:42 (harness.json). Hermes only (agent confound: other agents absent in Nov). Unlabeled excluded.
Held-out: hermes, started >= cutoff, labeled (428 label-0, 219 label-1). Bank: label-1 hermes, started < cutoff.
Score of a held-out turn: mean of top-3 cosine sims between x=normalize(ask+reply emb) and bank x, bank rows with different sid only.
Per arm threshold = 90th percentile of held-out label-0 scores (false-fire rate 10%). Metric: recall of label-1 at that threshold.
Arms: R (last 14 d bank), M (all months), Msub (M randomly subsampled to |R|, mean over 20 seeds), C0 (null: same days as R but label-0 hermes pre-cutoff turns; recall near 10% = matcher has no failure signal -> gate).
Bar KEEP: recall(M)-recall(R) bootstrap-by-sid 95% CI (2000 resamples, threshold fixed) lower bound > 0 AND recall(R)-recall(C0) > 0.05 (gate). If the gate fails -> INCONCLUSIVE. Msub vs M reported: separates history from count.
No reruns/softening.
