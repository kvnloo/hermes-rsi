# r61 prereg (written before the latency-outcome query; count run showed only marginals: 1715 asks, 185 sessions, 466 events, 119 event sessions)
Hypothesis: observed per-ask latency tracks a goal-3 outcome (next owner message is a redirect/repeat), so P12's latency ranker predicts something Kevin cares about.
Data: tek strict asks (gui/tui/desktop/local), non-last, r51 filters, messages <= SNAP 1795984893 (post-SNAP 63 asks reserved for P12). Off frozen split, reuses r51-r60 rows (fresh question on reused rows). No labels, no retrain.
Outcome: r5 TF-IDF LR surrogate (trained on judge labels, frozen-split train rows, thr 0.5; r5 precision 0.73 on its test) applied to the NEXT user message. Surrogate noise attenuates, not inflates, any association.
PRIMARY: within-session demeaned Spearman(log1p latency residualised on log len, redirect), session-bootstrap 1000 resamples, seed 0.
Bar: KEEP if estimate >= +0.05 and CI lower > 0. DROP (latency ranker is not goal-3 relevant, scope P12 down) if CI upper < 0.05. Else INCONCLUSIVE.
Descriptive only: raw between-session Spearman. Predicted-score vs outcome not run.
