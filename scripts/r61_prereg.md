# r61 prereg (written and committed before the run script executes; no score quantile of the LR on r60/r23 seen yet)
Hypothesis: a FIXED score cut, set once from the frozen test split, transfers: applied unchanged to an out-of-time window it fires at a rate near the budget.
Model: identical r60 recipe (tfidf char_wb 2-4, LR C=3 balanced) refit on frozen train rows (started < cutoff, ts <= until). Assert recall@10% on r60 reproduces 0.772 (+-0.005), else abort.
Cut: 90th percentile of LR scores over ALL calls (no dedup) of the frozen test split (rows started >= cutoff, ts <= until, from toolfail_rows). Not train scores.
Windows: (a) fresh = sessions started after the last r60 session, ts <= now-1h: count only; if <150 first-in-session positives, no verdict from it.
 (b) primary = r60 window (r60_rows.jsonl.gz, sha must be 90e4461241eb8f4b); (c) secondary = r23 window (r23_rows.jsonl.gz). Both fresh for the CUT, NOT fresh for ranking (r60 recall already known).
Primary metric: realised fire rate = share of ALL calls (no dedup) in the r60 window with score >= cut; session-clustered bootstrap CI (500, seed 1).
KEEP: point in [0.07, 0.13] and CI within [0.05, 0.20]. DROP: point outside [0.05, 0.20]. Else INCONCLUSIVE.
Secondary (reported only): first-in-session recall at the cut; false-nudge share (all calls); slow-class (tool_timeout+approval_timeout) recall at the cut; (tool,source) prior recall at ITS frozen cut (90th pct on test split, ties make it lumpy: report realised rate) and at the LR's realised rate; prior slow-class recall.
Guard: sidecar untouched, no retrain, T2/T3 not run. No hours lever, no PROPOSAL (r20 stands).
