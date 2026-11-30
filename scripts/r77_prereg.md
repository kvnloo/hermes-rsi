# r77 prereg (written before any te score of the rule)
Hypothesis: a suppress list of cd-stripped heads, fit on train OOF only, cuts fires on te by >=25% with first-pos recall loss <=0.05 at the r76 cut (te 0.90 quantile, frozen r61 LR).
Instrument (score-blind, scripts/r77_check.py, r77_head.py): train 165937 rows, 92323 terminal, 824 distinct heads, top-20 cover 0.787, all rows have a command key; not degenerate. OOF = GroupKFold(5) by profile+sid on all train rows, same tfidf-LR, cut = OOF 0.90 quantile 0.35624.
Rule (frozen now): suppress head h if OOF fires(h)>=100 and OOF precision(h) (cls not None among fires) <0.15. Non-terminal tools use head "<tool>". Rule list is computed by scripts/r77_run.py from train OOF only.
Score: te once. Reproduce r76 first (te terminal cls-None F=2820 at cut). Metrics: fires before/after over all te rows, first() recall before/after, precision before/after. Marked (approval-key) rows count as false fires (cls None).
Bars (r74 verbatim): KEEP if fire reduction >=0.25 AND recall loss <=0.05; else DROP.
Consequence: KEEP -> candidate precision filter for the pre_tool_call nudge (PROPOSAL only after fresh-window confirm). DROP -> false-fire diagnostic thread closed; next = slow-class recall gap (tool_timeout 0.30, approval 0.57 from r73).
