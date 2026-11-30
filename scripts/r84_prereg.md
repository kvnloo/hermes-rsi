# r84 prereg: timeouts that classify() labels None

Written before any class-None count. Seen beforehand: r84_calib.py on known exit_code==124 rows only
(672 rows; 592 carry `[Command timed out after Ns]` at the tail of `output`; all 672 have empty error),
and Hermes source (tools/environments/base.py, terminal_tool.py, code_kernel.py, code_execution_tool.py)
for the timeout message strings.

Hypothesis: classify() misses a material share of Hermes-emitted timeouts.

Data: tek, poteto, pc state.db read-only, role=tool, active=1, result ts < 1796017143 (2026-11-30 05:39:03Z).
JSON parse: raw_decode from the first character. A row is eligible only if classify() is None on the raw
content AND on the decoded object alone (so r83's suffix-recovered rows are not counted here).

Numerator rules (any one):
- E: parsed `error` matches, at its start, optional `MCP call failed: ` / `TimeoutError: ` then one of
  `Command timed out after <digit>`, `Cell timed out after <digit>`, `Script timed out after <digit>`,
  `browser-use exec timed out after`, `CDP call timed out after`, `MCP call timed out after`.
- M: tool terminal, exit_code != 124, `[Command timed out after Ns]` at the rstripped tail of `output`.
Both: drop the row if the call's full arguments contain `timed out after` (reported as excluded).

Metric: R = (sessions with a first tool_timeout positive under baseline+new) - (baseline sessions), over
baseline sessions. First positive = once per session, as toolfail's later-repeat rule.
CI: 2000 session bootstraps (seed 1) over sessions with a baseline or new row.
Bars: KEEP R>=0.10 and CI lo>0.05, and hand-check pass. DROP CI hi<0.05. Else INCONCLUSIVE.
Hand-check: 30 numerator rows (seed 1), or all if fewer; pass = at least 90% real timeouts.
Secondary (no verdict): row ratio; per-session-union hours (call ts -> result ts) baseline vs union.
Secondary set, never pooled: pipe-masked shell timeouts = terminal, exit_code 0, class None, command has
`timeout [opts] N[smh]` and a later single `|`, elapsed (result ts - assistant ts) >= N. Heuristic; elapsed
overstates for calls that share one assistant message.
Post hoc only: tally of unknown_sig for class-None rows.
Scope: label audit outside harness.json. No classify() change, no retrain.
