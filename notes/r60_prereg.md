# r60 prereg (written and committed BEFORE the script is run; sizing only, no savings claim, goal 3 unmeasured)
Hypothesis: after a terminal same_tool_failure count=3 warning, terminal calls that are (a) issued in a LATER assistant message than the trigger and (b) strictly failing account for a material share of chars.
Sessions/matcher/turn boundary: identical to r59 (tek state.db ro, window end 2026-11-29 22:40Z, first count=3 terminal row per session, turn = until next user message). Chars proxy (token_count NULL), cache_read excluded.
Exit status: parsed from tool row JSON "exit_code"; parse coverage reported; unparsed rows count as not-failing.
Strict failure = exit_code != 0 AND NOT (exit 1 with command's first token in grep/egrep/rg/test/[/diff/cmp/pgrep/which/git-diff-style probes). Loose = exit_code != 0.
Unit: failing-call chars = result content chars + that call's arguments chars (by tool_call_id), over (i) the 87 sessions' chars and (ii) all tek chars in window.
Clustering: bootstrap resampling clusters (cluster = first-60-chars of first user message), report with and without groot-audit sessions (any message mentioning groot-audit).
Verdict rule: if the 87 sessions are < 5% of all tek chars OR strict failing post-warning chars < 0.5% of all tek chars -> DROP, lane closed for goal 2 whatever the per-session share. Else if strict share of the 87 sessions >= 5% with cluster-bootstrap CI low > 1% -> KEEP-lead. Otherwise INCONCLUSIVE.
