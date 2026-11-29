# r31 prereg (written before the script runs)
Hypothesis: the shipped-recipe jepa-mse model (trained on frozen train, seeds 0-2) transfers to post-Nov-20 turns (r8 new_turns, 841 after r8b leak filter, mostly tek) as well as to the frozen test turns, label-free.
Metric (all turns, not only corrections): mean cosine(predicted latent, actual next-message embedding), seed-averaged prediction.
Contrast per set: model cos minus mean-embedding baseline cos (cos of train-mean next embedding to actual next).
Transfer bar: lift_new >= lift_test - 0.02 AND lift_new CI lower > 0 (session bootstrap).
Not a T1/T2/T3 claim; frozen split untouched. Descriptive about tek transfer; no training beyond the 3 baseline seeds, no labels.
