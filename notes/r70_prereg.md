# r70 prereg (committed before any test scoring)
Hypothesis: the ask text predicts whether the owner's NEXT message is a correction (labels.json == 1; judge sees agent reply tail + next message, not the ask), better than ask length.
Target: labels.json value 1 (CORRECTION per labels.RUBRIC), labeled turns only. Frozen split harness.json cutoff. Feasibility gate (checked before prereg, no model scores): test 647 labeled, 219 pos, 138 pos sessions; train 10306 labeled, 3366 pos. Gate (>=100 pos) passed.
Variant: char_wb 2-4 TF-IDF (min_df 3, 60k, sublinear) on ask[:2000], LR C=1 balanced, trained on labeled train only. No agent one-hot.
Baseline: len(ask) with sign fixed on train (flip if train AUC<0.5).
Metric: test AUC delta (variant - baseline), 500 session-clustered bootstrap resamples (seed 0), 95% percentile CI.
Bar KEEP: delta>=0.05 with CI lower>0 on ALL test AND on the novel subset (test asks whose normalized text (lowercase, whitespace-collapsed) never occurs in train asks): delta CI lower>0 there too.
Rules: if all-test passes but novel fails -> INCONCLUSIVE (template memorisation). If all-test fails -> DROP. Ranking only, no deploy claim. Report n novel and its positives; if novel positives <60 the novel guard is underpowered -> max verdict INCONCLUSIVE.
