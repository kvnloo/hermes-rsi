# r16 prereg (written before any late-half run; definitions may be tuned on the EARLY half only)
Hypothesis: in tek Opus sessions, terminal calls that blindly retry a just-failed command (same tool, near-same
normalised command, no write_file/patch/execute_code between) form streaks; the calls beyond the K-th failure are >=5%
of reconstructed input-side token-calls (r6 compaction-aware ledger, late half, Opus, T0 and split as r6).
Prior: r2 same tool+args = 1.03% of tool-result tokens; this differs only because each retry re-reads the whole context.
Failure: terminal result JSON exit_code != 0 AND not a benign nonzero (cmd starts grep/diff/test/[/rg/cmp/git diff/ls/which)
 OR exit_code==0 with output tail matching traceback/command not found/No such file/Permission denied. Audit 30 early flagged streaks, report precision.
Retry: next terminal call after a failed one, token Jaccard of digit/hex-stripped command >= 0.8; read_file/search_files/process_manage in between do not break it; write_file/patch/execute_code or a success do.
Primary K=3 (saveable = failing retries beyond the 3rd failure in a streak). Secondary K=2. Saveable weight = context chars at that call.
KEEP >=5% (late, session-cluster bootstrap CI lower >=3%); DROP <2% or CI upper <3%; else INCONCLUSIVE.
Upper bound only: stopping a streak does not make later calls free. Mechanism would be a pre_tool_call nudge, not the stop gate.
Split: r4-r6 late-half precedent, not harness.json (labels do not join to cost). Goal 3 not measurable offline.
