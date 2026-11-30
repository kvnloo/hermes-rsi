# r79 prereg (written before any r79 number)
Question (intervention side, advisor-shaped): after a slow-class (approval_timeout, tool_timeout) first-in-session failure, does the agent usually move to a DIFFERENT command shape that succeeds within K=3 calls, so a "use this shape instead" nudge has something to teach? Or does it retry the same command / never succeed (then the lever is approval policy, not nudge text)?
Rows: work/failures/toolfail_rows.jsonl.gz, ts <= split.until, ordered by ts within (profile,sid). Population = first-in-session rows (key profile,sid,cls) with cls in {approval_timeout, tool_timeout}. Train = started < cutoff (derive everything), te = started >= cutoff (confirm, directional).
Outcome (next K=3 rows in same session after the failing row; success proxy = cls None, NOT verified success):
 none = no cls-None row in next 3 / session ends; same = first cls-None row has identical whitespace-collapsed command (full args up to 4000 chars fetched from state.db read-only); rewrite = different command, same shape class; shift = different shape class.
Shape class (fixed before run): non-terminal tools = tool name; terminal = pycmd (python -c), heredoc (<<), pyscript (python/python3 file), pytest, git, cp_mv_rm, net (ssh/curl/wget), other; after stripping leading `cd X &&` and VAR=val.
Control: for each positive, same (tool, source) non-failing rows (cls None) in the same split, same outcome definition (next 3 rows after a passing call), weighted to the positive tool/source mix. Primary = P(shift) after slow first-pos minus control P(shift).
Lost time: sum of ts gaps (next row ts - failing row ts) per outcome category, hours, train and te; compare with the 30 min/approval estimate.
Bars (train primary, session bootstrap 500 seed 1):
 KEEP (nudge has content): P(shift) >= 0.40 AND diff vs control >= +0.15 AND CI lo > 0.
 DROP (nothing to teach): P(same)+P(none) >= 0.50 on train.
 else INCONCLUSIVE. te reported directional only (fresh window already reused 3 times).
Secondary: top-1 working shape given failing shape (train map) coverage of te shifts vs control top-1 coverage.
Diagnosis only: no model change, no PROPOSAL unless KEEP.
