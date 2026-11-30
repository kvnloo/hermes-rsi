# r65 prereg (written before run)
Hypothesis: at the frozen pooled LR top-10% cut, hours-weighted first-pos recall is within 0.05 of count recall, i.e. the pooled ranking does not spend fires on cheap classes (goal 4).
Weights (hours lost per event, ASSUMED, not measured per call): approval_timeout 0.5 (30-min estimate from rsi-hourly); tool_timeout 0.10 (sensitivity 0.5); every other class 0.02 (instant guard block, retry). Sensitivity grid reported in full.
Metric: sum(w*hits)/sum(w*n) vs count recall, on test split and on r23+r60 windows; session-bootstrap CI (500) on the difference.
Bar: KEEP "no cheap-class bias" if diff CI within [-0.05,+0.05]; DROP if CI lower < -0.05 under primary weights (then a weighted-selection prereg is next). Else INCONCLUSIVE.
Caveat: test split already used for r60-r63; no retraining, no new labels, cut = 10% of rows as r63 base.
