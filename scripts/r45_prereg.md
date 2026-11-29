# r45 prereg (written before r45_bank.py is run)
H: T1 retrieval (jepa-mse, k=3, mean cosine to true next msg, frozen split) is higher when the bank is the most recent
half of train corrections than a size-matched random half (5 draws, seeds 0-4). Recency vs size confound removed.
Metric: mean-cos delta (recent - random-half), paired bootstrap over test sessions (1000 reps).
Bar KEEP: CI lower > 0 and delta >= 0.005. DROP: CI upper < 0.005 -> no gain. Else INCONCLUSIVE.
Reference only: full bank. Gate: bank >= 100 corrections and recent half spans >= 3 days, else close lane.
