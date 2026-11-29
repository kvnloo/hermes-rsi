# r35 prereg (written before any token data touched)
Hypothesis: with perfect prediction (oracle), the input-side token-calls spent in the recovery span after failures-track tool_timeout calls,
net of a placebo span, are >= 5% of late-half tek Opus input-side token-calls (same denominator as r16/r33: sum of per-call context, `tot`).
Oracle first; the predictor (failures r32/r33 LR, recall ~10/68 frozen test) is only scaled if the oracle clears the bar.
- Frame: r16 late half (tek, model claude-opus-5-5, started_at>=T0, api_call_count>0, split at median start, r16 window logic, mismatch>20% sessions skipped).
- Timeout label: work/failures/r5_calls.pkl rows with cls=='tool_timeout', profile tek, joined by rid = tool message id (failures' definition verbatim, no new rule).
- Span: after the anchor tool message, the following assistant calls in the same window until and including the next same-tool call with cls None (success); cap K=5 calls; cost = sum of callctx of those calls.
- Placebo: per timeout, one random (seed 0) same-session same-tool anchor with cls None, not within 5 calls of any timeout; same span rule; unmatched timeouts dropped from both sides (count reported).
- Metric (ONE): net = (sum timeout span cost - sum placebo span cost) / tot. Bar 0.05. Session-cluster bootstrap CI.
- Control: timeouts/calls in the late frame must be within [0.0005, 0.006] else VOID (label port wrong).
- Everything else (find_root split, K sensitivity) is post hoc. Not the harness.json split, no model variant. A DROP is a goal-2 token result only; timeouts mostly cost wall-clock.
