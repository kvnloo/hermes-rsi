# r71 prereg (before any number)
Context: r64_gate.py 124 first-pos / 3837 fresh calls at ~02:25Z (bar 150). Fresh-window class counts were seen (kevin_header 30, timer_guard 12, approval 11, tool_timeout 9), no scores.
## FROZEN-CUT RERUN PREREG (to be RUN in r72, not this round; written now so it predates any fresh-window score)
Model+cut: frozen train LR (r62 head) and the r61 90th-pct cut, unchanged. Window: rows after r60 max ts, dedupe by r62 first(); gate = >=150 first-pos counted by the run script after dedupe.
Primary: all first-positives, recall at cut vs prior at the same realised fire rate; report realised rate. Secondary: seen-classes-only (exclude kevin_header, timer_guard), per class. No retune.
## r71 EXPERIMENT: approval_timeout caught-vs-missed diagnosis (train-only)
Hypothesis: missed approval first-positives (r70 setup: 5-fold GroupKFold by profile+sid, baseline pooled LR, k=10% per fold) are mostly command signatures unseen in the training folds' approval positives (coverage limit), not seen-but-ranked-low (ranking flaw).
Signature: tool + first two whitespace tokens of args "command" (parsed JSON; fallback tool name + first 40 chars of args). Seen = signature appears among approval_timeout first-positive rows in the fold's training part.
Metric: unseen-share among missed approval positives (U_miss) vs among caught (U_caught).
Bar: COVERAGE LIMIT if U_miss >= 0.50 AND U_miss - U_caught >= 0.20. RANKING FLAW if U_miss < 0.50 (most missed are seen signatures). Else INCONCLUSIVE.
Diagnosis only: no model change, no PROPOSAL. Test split, r23, r60, fresh window untouched. Descriptive session-bootstrap CI on U_miss - U_caught.
