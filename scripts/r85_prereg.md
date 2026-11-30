# r85 prereg: tight pipe-masked timeout rule

Written before any count under this rule. Seen beforehand: r84's pipe-masked heuristic (719 rows) and a
hand read of its 10 sampled rows (the rule comes from them).

Hypothesis: shell timeouts hidden behind a pipe (exit 0, classify() None) are a material share of timeouts.

Data: tek, poteto, pc state.db read-only, role=tool, active=1, result ts < 1796017143 (r84 cut).
First assert the baseline (714 tool_timeout rows, 541 sessions); abort if either drifts more than 2%.

Tight rule (all must hold):
- tool terminal; parsed result is a dict without an `approval` key; the assistant message has one tool call.
- Command with quoted strings blanked has a `timeout`/`gtimeout` word followed directly by N[smhd]
  (no options). The full command (quotes included) has exactly one timeout/gtimeout word; `--timeout`,
  `x-timeout` and `timeout=` forms are not counted.
- Full command has no `sleep`, `for`, `while`, `until` word. N >= 10 s.
- elapsed (result ts - assistant ts) in [N, N+5].
Follower list (intended bounds; reported apart, never in R or hours), matched anywhere in the command:
`tail -f/-F`, `--follow`, `logs -f`, `journalctl -f`, `log stream`, ping, nc, ncat, socat, tcpdump, dns-sd,
fswatch, inotifywait, watch, top, yes, http.server, uvicorn, vite, `run dev`, `serve`.

Numerator: rule rows, exit_code 0, classify() None (raw and decoded), a single `|` (not `||`) after the
timeout in the quote-blanked command.
Ground truth: rule rows (follower excluded) where the exit code is visible: nothing after the timeout in
the quote-blanked command contains `|`, `;`, `&` or newline (redirects `2>&1`, `>&2`, `&>` removed first).
Precision = share with exit_code 124. Bar >= 0.80 with n >= 10. Limit: unpiped commands may differ.
Placebo: numerator-type rows in [N-5,N), [N,N+5], (N+5,N+10]. Spike bar: window >= 3 x the mean of the two
placebos.
Hand-check: 20 numerator rows (seed 1; r84's 10 sample rows excluded), judged from command and output tail
only, elapsed hidden. Real = output cut off or missing its expected completion AND the timeout is not an
intended bound. Unclear = not real. Pass >= 16/20 (or >= 80% if fewer rows).

Metric: R = new-only first-positive sessions / baseline sessions; 2000 session bootstraps, seed 1 (as r84).
Verdict: KEEP R>=0.10 and CI lo>0.05 and precision, spike, hand-check all pass. DROP CI hi<0.05 (closes
this tight rule only). Else INCONCLUSIVE.
Secondary: rows, union hours baseline vs union, follower counts.
Consequence: this is the third label audit outside harness.json. KEEP -> r86 changes classify() and scores
it on the frozen split. DROP -> label-audit thread closes; r86 goes to exit-124 / live_guard drivers.
No classify() change, no retrain in r85.
