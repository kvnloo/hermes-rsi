# r23 prereg (committed before scripts/r23_reedit.py exists)

Hypothesis: on tek interactive edit turns, a re-edit of the stopped turn's files by a later turn of the same session within 24h
is readable, non-degenerate, and more frequent after evidence-missing turns (no run-type tool after the last patch/write_file, r6_common.ev kind run)
than after evidence-present turns. Not on the frozen split.

Disclosure: before this prereg I ran scripts/r23_units.py, which prints marginals only (no outcome by arm): 441 units, 184 sessions,
gui 413/local 22/tui 6, 89 censored (<24h to state.db end), 320 with a later turn <=24h, evidence-present 333 / missing 108, top path 7 units.
I did not look at re-edit by arm. The marginals were the reason to choose this design over the Retain T2/T3 A/A.

Units: file work/velocity/r23_units.json. Remove censored units. Remove paths edited in >=5 units (hot paths); drop units left with no path.
Opportunity unit = at least one later turn in the same session ending within 24h. Outcome Y = later_paths intersects unit paths, among opportunity units.

Bars (all must hold for PASS):
1. opportunity share >=0.70 in each of the two groups (missing, present);
2. present-group Y rate in [0.10, 0.85] (not pinned);
3. n missing opportunity units >=60;
4. diff = Y(missing) - Y(present) >= +0.10 and the 95% CI lower bound >0, bootstrap resampling SESSIONS (2000 reps, seed 0).
Read: PASS -> evidence-missing predicts same-session rework on tek; rerun r17 power on this outcome. NULL (CI contains 0) -> fourth null on "evidence-missing predicts trouble"; the proposal is to change Select, not deploy. Bar 3 or 1 failing -> VOID.
Secondary, labelled post hoc if run: next-human-redirect surrogate untouched (r6 covers it).
