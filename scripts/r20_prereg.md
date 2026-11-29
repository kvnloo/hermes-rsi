# r20 prereg (committed before r20_run.py is run)
H: a nudge threshold chosen on TRAIN only (sessions started < cutoff in toolfail_split.json), from 5-fold
session-grouped out-of-fold LR scores, as the lowest score whose cumulative top-down OOF precision >= 0.50
(min 20 fires), holds on the frozen test window at precision >= 0.40 AND recall >= 0.15 (first-in-session failures,
same repeat-drop as r1). Variant = r1 tfidf-LR (C=3, balanced). Baseline = smoothed (tool,source) prior, same procedure.
Secondary: recall on approval_timeout+tool_timeout at the LR threshold. Window frozen by `until` in toolfail_split.json.
Bootstrap (500, by call) CI on test precision. If no train threshold reaches 0.5 OOF precision -> report that (DROP).
Verdict: KEEP only if both bars met; else DROP. Not a nudge unless KEEP.
