# r33 prereg (written and committed before any test scoring)
H: the r32 tool_timeout LR (tool+source+args, char_wb 2-4 tfidf, C=3, balanced, fit once on ALL train, no tuning) ranks non-find_root first-in-session tool_timeout calls in the frozen test window above the (tool,source) prior at a top-0.5%-of-test budget.
Rows: r5_calls.pkl; train = cts<=until & started<cutoff (165937); test = cts<=until & started>=cutoff (47951). Gate (results/r33_gate.txt, denominators only): 116 tool_timeouts (matches r30), 68 non-FR first-in-session positives (N), 1079 test sessions, train/test session overlap 0.
Positives: first tool_timeout per session (by cts) that is not find_root (r31 FR regex). Pool: all 47951 test calls, FR calls stay in pool. Fires: top 0.5% (239) of test by score; dedup applies to positives only, fires are not deduped. Primary budget = top 0.5% of test by rank (comparable to r32); no train-threshold arm.
Prior arm: smoothed (tool,source) tool_timeout rate fit on train (m=5), ties broken by seeded noise (seed 0).
Metric: hits = fires that are positives. Diff = LR hits - prior hits; CI = session-cluster bootstrap 1000 reps (seed 1).
Run-at-all floor: N>=50 (met, 68). Expected LR hits ~0.15*68 = ~10 (train first-in-session recall 42/278).
Bar: KEEP if diff CI lower > 0 AND LR hits >= 5 (about half of expected). Otherwise DROP (clean, no count gate).
Descriptive only: precision = hits/fires; hours = gap sum of hits; hits whose args string appears verbatim in train; FR tool_timeout fires.
Assertions: no session in both train and test; test row count equals r30 (47951).
Dry mode: --dry uses train fold 0 (crc32(sid)%5==0) as fake test, fit on other folds; debug only. Real run exactly once; any rerun disclosed.
Next by outcome: KEEP -> park the class as ranking evidence; no PROPOSALS entry (precision ~7%, r20 closure stands); next round picks a non-tool_timeout class (dropped turns / guard blocks). DROP -> retire the tool_timeout ranking line.
