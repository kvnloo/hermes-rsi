# r32 prereg (written and committed before r32_transfer.py runs)
Profile join (r32_profile.py, run before this prereg, counts only): all 999 r8 new turns join uniquely to exactly one state.db sessions.id: tek 881 turns/153 sessions, poteto 109/22, pc 9/4, none 0, ambiguous 0. Profile is used only to subset; never a feature. No extract change needed (join by sid).
Hypothesis: the base-recipe jepa-mse (frozen train, seeds 0-2) next-embedding cosine lift over the train-mean baseline on tek-only post-Nov-20 turns (r31 filter: not in test sids, ask/next not in test texts) is not worse than on frozen test.
Metric: lift = mean(cos(pred,next) - cos(mean,next)); session-cluster bootstrap B=2000 seed 0 (r31 code). Gap = lift_tek - lift_test, CI from independent bootstraps of the two sets (difference of resampled means).
Bar (PASS): lift_tek CI lower > 0 AND gap CI lower >= -0.014 (rules out losing more than half of the 0.0288 test lift). If gap CI width (upper-lower) > 0.028 the round is descriptive and the verdict is INCONCLUSIVE regardless.
Secondary (descriptive, no bar): poteto-new lift (n expected ~80-100) and tek-new minus poteto-new gap; pc excluded (n<10 sessions).
Invariants: pooled new lift must reproduce 0.0239 (r31 json) within 0.0005; harness.json/frozen md5 unchanged.
Not a T1/T2/T3 claim; no labels, no retrain.
