# r53 prereg (committed before any latency query)
Hypothesis: MiniLM(ask)+len beats len alone (Spearman vs log1p per-ask latency) out of fold, rolling-origin, inside the 148 r51 train sessions (never the 37 r51/r52 test sessions; script asserts zero overlap).
Data: tek state.db read-only, snapshot ts<=1795984893, strict sources gui/tui/desktop/local, r52 asks() code reused. Sessions ordered by first clean-ask ts; test = last 20% (as r51/r52), excluded. Remaining train sessions split into 5 equal chunks by order; folds k=1..4 fit on chunks <k, eval on chunk k (whole sessions).
Fit rows: clean filters (r52 strict_filters=True). Eval rows: ask-time filters only (strict_filters=False), exact-text-unseen vs fit rows.
Alphas chosen inside each fold's fit only: inner split = last 25% of fit sessions by order, grid {1,10,100,1000,10000} for var, {1,100,10000,1e6} for base, pick best Spearman on inner val (ties: larger alpha); then refit on full fit.
Bar: pooled out-of-fold delta (var-base) >= 0.05 AND session-bootstrap (2000, seed 0) CI lower > 0. Also report per-fold delta/sign, delta with largest eval session dropped.
Min eval: fold needs >=10 eval sessions and >=50 rows else merge with the next fold (rule fixed now). FAIL = bar not met. Verdict stays scoped: stability of ranking across time splits; not time-to-done, no outcome link, no nudge. Off frozen split, no labels, no retrain, ridge off-plugin.
Also count only (no latency): post-SNAP strict asks/sessions, poteto ask/session counts.
