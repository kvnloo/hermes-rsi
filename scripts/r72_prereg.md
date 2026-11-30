# r72 prereg (before any number)
Gate for the frozen-cut rerun: r64_gate.py 141/150 first-pos at 02:37Z, not met, fresh window NOT scored this round.
Hypothesis: the 500-char args cap in toolfail.extract hides discriminative text; featurizing args capped at 4000 chars (full DB value) raises approval_timeout first-positive recall at the same fire rate.
Setup: identical to r70/r71 (r62 head train rows, first() dedupe, 5-fold GroupKFold by profile+sid, pooled char_wb TF-IDF LR C=3 balanced, k=10% per fold). Only change: text = tool+source+args[:4000] re-read from state.db (ro) by (profile, tcid). Rows, labels, folds asserted identical. Missing tcid in DB -> keep the 500-char args (count reported).
Primary: approval_timeout recall (baseline arm 0.592 expected, 155/262). Bar: variant-base >= +0.05 AND pooled count recall diff >= -0.03. Else DROP (or INCONCLUSIVE if diff in 0..+0.05 with CI spanning 0). Descriptive session-bootstrap CI (300).
Also report: tool_timeout, guard recall, share of rows whose DB args exceed 500, realised fire rate. Diagnosis only: no model change, no PROPOSAL. Test split, r23, r60, fresh window untouched. cd-strip queued for later.
