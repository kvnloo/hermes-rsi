# r50 prereg (committed before any query)
Hypothesis: per-ask latency (real owner msg -> last assistant msg before next real owner msg) on tek state.db
(non-cron/kanban, r49 injection filter + dedup) is a usable target: n>=100 asks, no bucket >80%
(<1m,1-5m,5-30m,30m-2h,>2h), session-clustered bootstrap CI on median.
Validity counts reported: asks with no assistant reply (kept, not dropped); last ask per session (right-censored);
share of latencies within +-60s of 1800s multiples (approval timeouts); windows containing an injection.
Not frozen split, tek only, no model, no labels. Pass => r51 one model test; fail => close outcome-targets, P9 stands.
Timestamp semantics hand-checked on 3 sessions.
