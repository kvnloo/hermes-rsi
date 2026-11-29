# r33 prereg (written before r33_t3_ext.py is run)

Hypothesis: the shipped T3 gate input (base features = ask emb + reply emb + tool counts, LR C=0.3 balanced, trained on frozen train)
carries correction-risk signal on EXTERNAL labelled turns: the 300 current-judge labels in work/p7 (hermes, Nov 18-29, disjoint
from frozen labels by key), after dropping any turn whose sid is in the frozen turn set.
Metric: AUC of the gate score vs the p7 binary label; session-cluster bootstrap (2000) CI.
Pass: AUC CI lower > 0.5. Also report: base-only AUC on frozen test (reproduce), gap = ext - test with CI (descriptive),
detectable AUC given n and pos rate (from bootstrap width).
No history features (p7 turns are sampled, session history incomplete). Judge drift between frozen labels and the current judge
is a confound (r30: 0.367 -> 0.300 on 60 relabelled turns), stated, not corrected. No retrain, no new labels.
Not the frozen-split T3 number (0.554 includes history).
