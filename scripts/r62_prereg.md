# r62 prereg (committed alone before the run script exists; no test/r23/r60 score of any OVR model seen)
Counts gate (seen): first-in-session tool_timeout positives: test split 96, r23 22, r60 28 (train 352). Primary = frozen test split (96 >= 40, ok). r23+r60 pooled (50) = secondary, NOT fresh for ranking (r60 pooled recall 12/28 known).
Train-only diagnosis (scripts/r62_cv.py, GroupKFold-5 by session, frozen train rows only): tool_timeout first-pos recall@10% of dedup rows: pooled LR 0.491 vs one-vs-rest LR 0.682 (352 positives). 447/471 train timeouts are `terminal`; 18% of timeout args are truncated at 500 chars.
Hypothesis: a slow-class head (LR one-vs-rest for tool_timeout, same tfidf char_wb 2-4, C=3, balanced, fit on frozen train rows) fused with the pooled LR improves tool_timeout first-positive recall at an EQUAL fire count.
Variant score = max(pct_rank(pooled), pct_rank(ovr)) where pct_rank is the in-window percentile; baseline = pooled LR (r61 recipe) score alone.
Eval set: test-split rows dedup'd (first-in-session positive per class, plus all negatives; same `first()` as r60/r61). Fire count k = 10% of rows, same k for both arms.
Primary metric: tool_timeout first-positive recall at k, baseline vs variant, paired delta, session-cluster bootstrap CI (500, seed 1).
Guards (must hold): pooled first-positive recall@k drops <= 0.02 point; approval_timeout recall drops <= 0.05 point.
KEEP: delta >= +0.10 AND CI lower > 0 AND guards hold. DROP: delta CI upper < 0.05, or a guard fails. Else INCONCLUSIVE.
Secondary (report only): r23+r60 pooled windows same metrics; per-class recall deltas; false-nudge share at k.
Sidecar untouched, no retrain of the shipped model, T2/T3 not run, no PROPOSAL (r20 stands).
