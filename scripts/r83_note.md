# r83: do text suffixes hide failures from classify()?  Verdict: DROP (prereg 2ec740b)

Hermes appends text after some result JSON; json.loads then fails and toolfail.classify() returns None.

- Data: tek+poteto+pc state.db read-only, active tool rows before 2026-11-30 05:30Z: 263,620.
- Baseline labelled 7,010. raw_decode variant recovers 96 more: R = 0.0137, bootstrap CI 0.0109..0.0165
  (2,898 sessions with a labelled or recovered row). KEEP needed >=0.10; DROP bar CI high < 0.05.
- By class (base / recovered): approval_timeout 500/16, execute_code 326/15, tool_timeout 715/16,
  script_flag 440/13, overwrite_refusal 302/9, recursive_delete 145/7; others <=4. Full: results/r83_out.json.
- tool_timeout hours (call ts -> result ts, per-session union): 46.8 -> 47.4 (+0.6 h).
- By profile: tek 77, pc 11, poteto 8. 45% carry "[Tool loop warning"; sample also shows LSP diagnostics
  and subdirectory-context suffixes.
- Sample of 30 recovered rows (seed 1), read from truncated fields: 28 clean; 1 is a "command parser limit
  or malformed executable payload" flag put in script_flag_block by the catch-all "Command flagged as
  dangerous" regex; 1 is an
  overwrite refusal labelled sysgraph_guard because the file path contains "sysgraph-guard". This is a
  baseline regex-order defect; post hoc (r83_post.py) it hits 1 of 731 baseline sysgraph_guard rows
  (error-prefix check only), 0 of timer_guard.
- Not done: the advisor suggested sizing masked timeouts (shell `timeout N` hidden by a pipe, exit 0).
  This round tested the parse miss instead, so masked timeouts remain unmeasured.
- Plugin install scope (open since r82) still unchecked: listing the profile plugin dirs was blocked
  for this session.
- Scope: label audit, not harness.json; no model change, no retrain. A 1.4% label gain does not justify
  a PROPOSAL.
- The DROP closes only "text appended after a JSON object". Text prefixes, non-JSON results and timeouts
  with an exit code other than 124 were not tested.
- Not measured: the loop warning fires at count >= 3, so those recovered rows are likely repeats the
  first-positive rule would drop.
