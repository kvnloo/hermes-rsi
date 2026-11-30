# r88 prereg (committed with scripts/r88_run.py before any sleep-vs-outcome count by this script)
Hypothesis: a terminal call whose literal straight-line `sleep` total is >= its own time limit ends in
tool_timeout (toolfail.classify), often enough and with enough coverage to justify a pre-call nudge.

Window: the toolfail_split.json TEST split (not harness.json), all calls, ro. Rows = toolfail_rows.jsonl.gz;
full args joined from r5_calls.pkl on (profile, sid, call ts, tool, 500-char prefix); unresolved joins are not
fired (counted). No parameter is fitted.
Rule: tool=terminal, background not true, stratum "straight", S >= L. S = sum of literal sleeps (s/m/h/d) in
command segments outside quotes/heredocs; `timeout N sleep M` counts min(N, M). L = call `timeout` arg, else
180 s (inferred in r68, not read from config).
Secondary strata (reported, not in verdict; used only when no straight sleep exists): loop (inside a loop body),
cond (inside if, or right after ||; `case` not detected), bg (that sleep ends in & or has nohup), hidden (sleep only inside
quotes/heredocs). `var` sleeps carry no number. Loop/cond/bg S counts each sleep once.
Order: `check` (20 train parses, outcomes hidden; parser fixes allowed, then committed) -> `counts` (fires and
positives separately) -> `score` only if fires >= 40, else INCONCLUSIVE unscored.
Metrics: precision = tool_timeout fires / all fires; coverage = first tool_timeout per session caught / all such.
KEEP: precision >= 0.70 AND coverage >= 0.10. Otherwise DROP (coverage < 0.10 drops the lever at any precision).
Point estimates decide; session-bootstrap CIs reported.
Baselines (reported): straight-line sleep with S < L; frozen r61 pooled LR (train rows, args[:500]) top-N at the
same fire count N.
No hours claim follows from any outcome (a long sleep may be an intended wait; the gap is not a saving).
KEEP feeds only a nudge candidate P11 ("sleep total exceeds the limit: use background+notify or raise timeout").

Already seen before this prereg: r5 family hours (sleep/poll/wait 6.3 h of 36.7 h train tool_timeout, regex
includes `wait`/`poll`); r5 test tool_timeout positives 116; r81 `sleep` token showed no lift in rewrites;
r84 hand-read: 2 of 10 pipe-masked rows were `sleep N;` prefixes judged false, 719-row set includes sleeps;
r31 note that no single shape carries timeout hours. No sleep-sum-vs-limit number has been viewed.

## Parser check (20 train parses, outcomes hidden, before commit)
19 of 20 read as correct; 1 wrong (a `sleep 100` before an unrelated `for` loop was labelled loop). Fixed:
loop/cond/bg now apply per sleep, not per command. The same 20 re-printed after the fix read correct. Also fixed:
`sleep 200 > file` parsed as var because of the redirect target.
