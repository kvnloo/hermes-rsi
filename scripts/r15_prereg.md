# r15 prereg (written before any rule/LR outcome is computed)
Hypothesis: Hermes' own detector (tools/approval_detection.detect_dangerous_command, read-only import) run on the FULL
command text, optionally restricted to sources whose train precision >= 0.25, gives a pre-call nudge set with >= 2x the
precision of the LR top-N at the same N (N = rule fire count) for the primary block classes.
Positives (primary): first-in-session test calls with cls in {script_flag_block, recursive_delete_block, heredoc_block}.
Secondary (reported separately): primary + approval_timeout.
Split: work/failures/toolfail_split.json (cutoff, until), same row filter and repeat-drop as toolfail_eval.py.
Metric: precision (positives among fires / N) at matched N; recall reported too but not the decision metric (tautological).
Arms: rule (detector, 3 families), rule+source (source train precision >= 0.25), LR-any (r1 model), LR-primary (LR trained on
primary label; the stronger comparator and the one the bar is judged against).
Bar: KEEP if rule+source precision >= 2x LR-primary precision at its N AND session-cluster bootstrap CI of the paired
difference excludes 0. DROP if the CI excludes 0 the other way or ratio < 1. Else INCONCLUSIVE.
Gate: primary test positives >= 50, else INCONCLUSIVE and stop (no loosening). LR-any recall@10% must reproduce ~0.71.
Caveat reporting (not a hypothesis): precision by source and by test day; detector version is today's (guards drifted).
