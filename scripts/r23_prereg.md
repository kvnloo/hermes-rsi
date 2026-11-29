# r23 prereg (written before the run script)
Hypothesis: the r1/r21 gate (tfidf-LR C=3, trained ONLY on the frozen snapshot train rows, no retrain, no label-regex edits)
transfers to an out-of-time window: sessions starting after snapshot `until` (1795937447) with call ts <= now-1h.
Gate (counts only, run before this prereg, scripts/r23_gate.py): 12151 calls, 219 sessions, 222 first-in-session positives.
Deviation from advisor: advisor proposed >=15k calls; I gate on positives (>=150) because CI width depends on positives. 12k calls < 15k.
Metric: recall@10% of first-in-session failures (repeat of same (profile,sid,cls) dropped), LR vs (tool,source) prior fit on the same train rows,
session-clustered bootstrap CI (500 reps, seed 1).
KEEP (gate transfers): LR point >= 0.60 AND LR CI lower > prior point. DROP: LR point < 0.50 or CI lower <= prior point and point < 0.60. Else INCONCLUSIVE.
Descriptive only: per-class positives; r21 frozen split value 0.711; unresolved parked prompts not measurable from rows.
New rows frozen to work/failures/r23_rows.jsonl.gz with sha.
