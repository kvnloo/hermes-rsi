# r20 prereg (committed before any late-half run; NOT the harness.json split)
Hypothesis: in late-half tek Opus gui+subagent sessions with api_call_count>40, the fixed prefix
(P tokens re-read on every call after the first) is >= 0.25 of those sessions' cache_read tokens.
Half split: same median of started_at over tek claude-opus-5-5 api_call_count>0 sessions as r17.
Model: per session total prompt T = cr+cw+in = P*N + S/c, N=api_call_count, S = sum over assistant calls of
cumulative chars (content+tool_calls, compacted=0) of messages before that call; fit (P, 1/c) by OLS on EARLY half
only, per source group (gui, subagent). Prefix share of cache_read = sum(P*(N-1))/sum(cr) over the bucket.
Validity gate (early fit, evaluated on late): aggregate |sum pred T - sum T|/sum T <= 0.15 AND median per-session
|rel err| <= 0.25. If gate fails -> INCONCLUSIVE, no post hoc rescue.
Also report: bucket share of total late Opus cost (r17 estimator), prefix cache_read cost as share of total late Opus cost.
Verdict: KEEP if gate passes and share >= 0.25 (lever: prefix/tool trimming); DROP if gate passes and < 0.25
(history growth dominates).
