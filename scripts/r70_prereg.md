# r70 prereg (before any number)
Hypothesis: fitting the pooled LR with class weights from measured durations (approval 0.286 h, tool_timeout 0.067 h, all other classes floor 0.02 h; r66 means) raises hours-at-risk recall at top-10% vs the unweighted pooled LR.
Data: TRAIN split rows only (r62 `tr`), first-positive dedupe + negatives as in r62 evalset. Test split, r23, r60 and the fresh window are NOT touched.
CV: 5-fold GroupKFold by profile+sid, vectorizer fit inside fold (r62 settings), LR C=3 class_weight=balanced; variant multiplies sample_weight = w_class / mean(w over positives) for positives, 1 for negatives. k = 10% of each held-out fold.
Metric (primary): hours recall at k = sum(own measured call-to-result h of fired positives; guards 0.02 h floor) / total, pooled over folds' out-of-fold scores. Secondary: count recall, guard-class count recall (classes other than approval/tool_timeout).
Bar (point estimate): KEEP-as-diagnosis if hours recall diff >= +0.05 AND count recall diff >= -0.03 AND guard count recall diff >= -0.05. Otherwise DROP; hours diff in (0,0.05) with guards ok = INCONCLUSIVE. A CV win is diagnosis only: no PROPOSAL, no model change until a fresh window.
Session-bootstrap CI reported descriptively, not part of the bar.
Gate note: r64_gate.py read 3560 fresh calls / 115 first-pos at 02:10Z (vs 1704/46 at ~00:16Z): ~1k calls/h, pooled-150 ~03:10Z, tool_timeout ~100 is >1 day out (8 in 3560).
