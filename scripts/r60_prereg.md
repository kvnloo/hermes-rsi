# r60 prereg (written before the run script executes)
Hypothesis: the r1/r21 toolfail gate (tfidf-LR C=3, trained only on the frozen train rows, no retrain) transfers to a THIRD
out-of-time window: sessions that started after the last session in r23_rows (disjoint from r23), call ts <= now-1h.
Metric: recall@10% of first-in-session failures (repeat (profile,sid,cls) dropped), LR vs (tool,source) prior,
session-clustered bootstrap CI (500, seed 1). Also reported: false-nudge share at the 10% budget, recall per class.
Gate: >=150 first-in-session positives. If fewer: sizing only, no verdict.
KEEP: LR point >= 0.60 AND LR CI lower > prior point. DROP: LR point < 0.50 or (CI lower <= prior point and point < 0.60). Else INCONCLUSIVE.
Guard: T2/T3 untouched (no sidecar change, no retrain).
