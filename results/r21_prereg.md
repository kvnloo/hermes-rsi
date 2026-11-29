# r21 prereg (written before scripts/r21_xsession.py exists)

Arm-blind look (r21_blind.py, no outcomes, no arms): 49 poteto evidence-missing edit stops, 41 on 11-21, newest
state.db msg 11-29 08:06Z. Paths are absolute (no per-task worktree prefix), so raw paths are comparable.

Hypothesis: a cross-session outcome ("a DIFFERENT session edits a file the stopped turn edited, within 72 h")
is non-degenerate in BOTH arms, so P1 can read it on tek.

Definitions
- Stop unit: per session, its earliest evidence-missing edit stop (n_changed>0, evidence_present=0) in the 152-row
  work copy data.db (live data.db not touched; r19 hit sqlite 14).
- File set F: patch/write_file paths in the stopped turn (assistant msgs after the last user msg up to the stop ts).
  Same rule both arms; no post-nudge edits.
- Hot files: any path edited by >=5 distinct poteto sessions in all of state.db (arm-blind). Removed from F.
  Stops with empty F after removal are "no file" (not readable).
- Outcome Y: another session (session_id != stopped session) has a patch/write_file on a path in F, with ts in
  (stop ts, stop ts + 72 h]. Window censoring: stop ts + 72 h <= newest message ts, else censored (not readable).
- Opportunity O: >=1 other session has any patch/write_file in the window.

Bars (per arm, ALL must hold for KEEP)
1. readable (has F, uncensored) >= 0.90 of units.
2. O >= 0.80 of readable units.
3. Control Y rate among readable in (0.05, 0.95) (not pinned).
Report Clopper-Pearson CIs. n ~32/17 supports NO arm-difference claim; none will be made.

Secondary (arm-independent): same Y on all tek edit stops (state.db tek profile, one stop per session = earliest
turn with edits, stop ts = last assistant msg of that turn, same hot-file rule computed on tek, same 72 h window).
Reported as base rate for a future P1-on-tek power figure.

Verdict rule: if bar 2 or 3 fails in control -> DROP, outcome lane closed, no post hoc redefinition. If all pass ->
KEEP as a P1 addendum with the tek base rate. Otherwise INCONCLUSIVE.
