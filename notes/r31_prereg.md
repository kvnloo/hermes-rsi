# r31 prereg (written before any cost-by-label table)
Feasibility (results/r31_feas.txt): 300 turns, 129 sids, 128 costed; model 293 opus-5-5, 6 opus[1m], 1 gpt -> model-routing question UNTESTABLE here (drop). Children: 433 child sessions via parent_session_id, $2530.
H: correction rate of turns in the top tercile of session rollup cost (own + direct children, USD) exceeds bottom tercile by >= 0.15 (sizing association only, not savings, observational).
Unit: turn; terciles over sessions (by session cost, cut on sessions); bootstrap resampling sids, 2000 draws, seed 31; KEEP iff diff>=0.15 and CI lower >0; INCONCLUSIVE if any tercile <40 turns; else DROP.
Secondary (descriptive): batch1 (items 1-180 in order) vs batches 2-3 split of same diff; rollup excluding children.
Labels: current judge only, work/p7/labels.json; not harness split. No new labels this round (n fixed at 300).
