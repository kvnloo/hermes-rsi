# r81 prereg (written after pair counts, before any enrichment number)
Counts (r81_count.py): tool_timeout first-pos terminal with a non-failed same-head terminal call within 3 calls:
discovery half (session md5 parity 0, train+te) 60 pairs; confirm half (parity 1) 65 pairs. Timeout class = classifier
`Error executing tool: timed out | exit124` (piped timeouts with masked exit code are undercounted: limitation).
H: the rewrite after a tool_timeout adds a fix-family token (background/nohup/timeout/pipe-limit/narrower path etc.)
more often than a matched ordinary call's rewrite does.
Method: pair = failed call -> next terminal call within 3 calls, cls None, same stripped head (cd/env stripped, basename).
Control = every ordinary (cls None) terminal call -> next same-head call within 3 calls, same session. Diff = tokens
(shell words split on whitespace, plus args-JSON key names) in the second call not in the first, from uncapped args (CAP 4000).
Families: on discovery half only, tokens added in >=3 failure pairs with add-rate in failures >= 2x control add-rate (discovery control);
top 10 by count frozen to families.json BEFORE touching confirm half.
Metric: share of confirm-half pairs whose diff adds >=1 frozen token, failure vs control with head-matched weighting
(failure head mix applied to control per-head rates); session-bootstrap 500 draws, 95% CI.
KEEP: diff >= +0.15 and CI lo > 0. DROP: CI hi < 0.15 (reachable at n=65: SE ~0.06). Else INCONCLUSIVE.
Consequence: KEEP -> PROPOSAL addendum with nudge text from the frozen families; DROP -> close agent-side content for tool_timeout, track moves to gate side (P3/P5).
No model change; descriptive on state.db ro, outside harness.json.
