# r25 prereg (written before script)
H: the r8b refreshed variant (base + 841 unlabelled turns, jepa-mse) PASSES the shipped Retain rule (reject iff T1 < current - 0.005), using the gate's fixed-seed (0,1,2) 3-seed mean vs the same-seed base mean, on the frozen split (n219).
Bar: PASS = var3 >= base3 - 0.005. Secondary: 5-seed mean, T2 top1 diff. Replay of stored r8b per-seed numbers, no new training; passing means "no regression", not "improvement".
Caveat: real `train` drops unlabelled turns (r8), so a live retrain would not reproduce this variant.
