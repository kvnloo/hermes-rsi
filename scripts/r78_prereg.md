# r78 prereg (before any score)
Hypothesis: a separate one-hot block for the cd/env/timeout-stripped command head (scripts/r77_head.head), hstacked (weight 1.0, vocab fit inside each train fold, min_df=2, fixed, not tuned) to the r72 base char_wb tfidf LR, raises slow-class (approval_timeout + tool_timeout) first-positive recall at the same 10% per-fold fire rate.
Setup: identical to r72 base (r62 head train rows, first() dedupe or cls None, GroupKFold(5) by profile+sid, LR C=3 balanced, lexsort tie-break). No DB re-read, 500-char args as in base. 4000-char cap NOT tested (r72 already saw it on these folds).
Instrument gate: base arm must reproduce r72 (165182 rows, 2979 pos; approval 0.592, count 0.694, tt 0.474), else stop.
Primary: slow-class (approval+tt first-pos) fire rate diff var-base, paired session bootstrap 1000 (seed 1). Guard: count recall diff >= -0.03.
KEEP: diff >= +0.05 and CI lower > 0 and guard ok. DROP: CI upper < +0.05 (closes feature-tweak thread). Else INCONCLUSIVE.
Diagnosis only; no model change; no PROPOSAL unless KEEP. Slow-class positive count printed before scores.
