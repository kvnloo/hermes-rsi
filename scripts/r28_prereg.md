# r28 prereg (written before any outcome-shaped number; counts-only gate was not yet read when this was written)

Context: kevin_header is a pre_tool_call refusal in ~/.hermes/hooks/material-floor/floor.py (header rule dated
11-28 18:44). It refuses detector-flagged terminal/execute_code calls that lack a `# KEVIN/WHY/RISK/UNDO` header,
before Hermes' approval card is raised, so it pre-empts approval prompts (r27 "excl kevin_header" is the right
denominator for approval timeouts).

Hypothesis: the block recurs within a session, so one nudge after the first block (the header template) would
prevent later ones.
Population: detector-flagged (tools.approval_detection) terminal/execute_code calls, all profiles/sources, with
ts >= first kevin_header block ts (rule start), whole window (not the harness split).
Metric: P(block | an earlier kevin_header block exists in the same session) vs P(block | none yet).
Note: calls already containing a header (hdr) are kept in the denominator; sensitivity: restrict to calls with no header.
Unit: session-clustered bootstrap (2000 resamples, seed 28) for the ratio of the two rates.
Bar: ratio >= 3 AND CI lower bound > 1.
Gate (counts only, set before reading it): >= 100 blocks and >= 20 sessions with a block, else VOID, bar not loosened.
Claim scope: recurrence count for goal 3; r20 found these blocks cost about 0 hours, so no goal-4 hours claim.
Fallback if gate fails: exit-124 tool_timeouts whole window, counts-only gate first.
