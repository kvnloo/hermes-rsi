# r51 prereg (committed before any query touching latencies)
Hypothesis: MiniLM(ask) + log1p(ask length) ranks per-ask wall-clock latency better than log1p(ask length) alone on tek state.db.
Not the frozen split (harness.json joins 0/690). No labels, no retrain. Off-plugin ridge models.
Snapshot: messages with timestamp <= SNAP (epoch, set in script at run time, printed with row counts).
Population: tek state.db, source in gui/tui/desktop/local, r50 ask-construction loop verbatim (injection filter, dedup),
non-last asks only, has assistant reply, window gap not in 1790-1810 s, no injection in window, no absorbed duplicate.
Counts must land near r50 (strict 2862, clean 2197) before modelling; else report and stop.
Split: sessions ordered by first-eligible-ask time; last 20% of sessions = test. Fixed now.
Target: log1p(latency s). Features: baseline log1p(len(ask)); variant MiniLM(ask[:1000]) (sidecar encode()) ++ same length. Ask-time only.
Model: Ridge, alpha in {1,10,100,1000,10000} chosen by GroupKFold(5) by session on train only.
Metric: Spearman(pred, log1p latency) on test. Delta = variant - baseline, paired session-cluster bootstrap (2000), 95% CI.
PRIMARY population: test asks whose exact text is unseen in train. SECONDARY: all test asks. Print exact-repeat count.
Bar: primary delta >= 0.05 and CI lower > 0 => KEEP (ask text ranks wall-clock latency on tek; NOT time-to-done, includes approval waits).
CI contains 0 or delta<0.05 => DROP/INCONCLUSIVE; outcome-target lane closed, P9 stands.
Encoder offline (HF_HUB_OFFLINE=1); load failure => round blocked, no workaround.
