# r32 prereg (written before any outcome code)
H: a tool_timeout-label tfidf-LR (features = text(r)=tool+source+args only; no head/gap/result) ranks non-find_root tool_timeout calls above the (tool,source) prior at a 0.5% fire budget, train-only.
Rows: r5_calls.pkl, cts<=until and started<cutoff (r31 train, 165937 calls). Folds: crc32(profile/sid)%5 (r31). Vectorizer+LR fit per fold on other 4 folds (OOF). Test rows untouched.
Arms: prior = OOF smoothed (tool,source) tool_timeout rate (m=5), ties broken by seeded noise; LR = char_wb 2-4 tfidf, C=3, balanced.
Budget: top 0.5% (829) by score across all train calls (FR calls compete; they are not removed from the pool).
Metric: hits = fired non-FR tool_timeout calls (FR = r31 regex). Diff = LR hits - prior hits, session-cluster bootstrap 1000 reps.
Bar (set from arithmetic: 383 non-FR positives, precision 0.25 would need 207 hits, unreachable): KEEP if diff CI lower > 0 AND LR non-FR hits >= 40 (~10% recall). DROP if CI lower <= 0 or hits<40 (clean DROP, not INCONCLUSIVE; no count gate exists).
Descriptive only: FR hits, hours (gap sum of hit calls), precision, per-fold hits.
