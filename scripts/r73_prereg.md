# r73 prereg (before any fresh-window score)
Cites the frozen-cut rerun prereg in r71_prereg.md (29d905f): model, cut, window, primary/secondary are as written there; this file only adds verdict bars. Bars were chosen after seeing fresh CLASS COUNTS (gate: 156 first-pos / 4920 calls at ~02:55Z; kevin_header 41, timer_guard 13) but before any score.
Hypothesis: the frozen r61 recipe (train-only tfidf char_wb LR C=3 balanced; cut = 90th pct of all-call test-split scores, 0.33588) transfers prospectively: on sessions started after the last r60 session (ts <= now-1h), first-in-session recall at the fixed cut >= 0.55 and exceeds the (tool,source) prior at the LR's realised fire rate by >= 0.10.
Row sets: reuse r61 evalwin verbatim. Fire rate and prior top-k use ALL calls; recall uses first-in-session positives (first() over rows sorted by ts, key profile+sid+cls). Window rows are sorted by ts and frozen to work/failures/r73_rows.jsonl.gz (sha recorded).
Pre-flight (abort before scoring fresh if any fails): cut == 0.33588 (+-1e-4); r60_primary reproduces r61 (recall 0.685, hits 213, fire 0.0718). Run script re-counts first-pos after dedupe; <150 -> sizing only.
Primary: recall_at_cut, session bootstrap CI (500, seed 1), realised fire rate.
Secondary: (a) excluding kevin_header, timer_guard (train positives 7 / 2, as in 29d905f); per-class recall; false-nudge share; prior recall at LR rate.
KEEP: recall >= 0.55 AND recall - prior_at_lr_rate >= 0.10. DROP: recall < 0.45. Else INCONCLUSIVE.
Reading rule: if primary misses but (a) is >= 0.55, call it new-class coverage, not ranking decay (no "ranking decayed" claim either way from primary alone).
Diagnosis only: no model change, no PROPOSAL (r20 stands).
