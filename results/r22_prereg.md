# r22 prereg: A/A false-reject rate of the shipped Retain gate (written before the script)

Rule under test (artifacts.py:99-110): reject new bundle iff T1_new < T1_cur - 0.005 (RETAIN_TOLERANCE). Only T1 is checked.
Data: the 5 same-data, same-split, different-seed T1 values in results/r8_jepa_refresh.json (mse_base[:,0]; no retrain this round).

Hypothesis: with identical data, the shipped rule falsely rejects a same-quality retrain more than 5% of the time.
Metric: A/A false-reject = fraction of the 20 ordered (cur,new) seed pairs with new < cur - 0.005.
Bar: FAIL (gate unsound) if rate > 0.05. Also report seed SD, and the tolerance giving <=5% (smallest tol >= max pairwise diff is the only one reaching 0 on n=5).
Planted-regression power: shift new by delta in {0.005,0.01,0.02,0.04}; report reject rate. A usable gate rejects >=0.8 at delta 0.02.
Real contrast: nce arm (mse_base vs nce_base T1) must reject 20/20 pairs (sanity).
Limits: n=5 seeds (SD itself uncertain), T1 only, not the frozen-split harness.json rerun, no model retrained.
