# r51 prereg (committed before run)
H: on single-ask sessions, ask-time MiniLM(ask) embedding ranks top-decile real session tokens better than a baseline of log ask length + source + model pin.
Data: tek+poteto+pc state.db (mode=ro), root sessions (children rolled up as r50), tokens = in+out+cache_write > 0, exactly ONE user message, source in {kanban, oneshot}, dedup by md5 of first 300 chars of ask (keep earliest). Feasibility count (r51_count.py, counts only): dedup n 1665 overall; kanban 1131, oneshot 350.
Off frozen split (r48: 0/690 test turns joinable); no correction labels, so no savings or routing claim.
Split: time order by started_at, oldest 70% train, newest 30% test. Also drop test asks whose first-300-char hash appears in train (dedup already guarantees).
Target: test positive = test tokens >= 90th percentile of TRAIN tokens (threshold fixed from train). Ridge on log1p(tokens), alpha chosen by 5-fold CV on train; models: base = [log ask len, source one-hot, model one-hot]; var = base + MiniLM(ask[:512 chars]).
Metric: test AUC for positives, delta var-base, bootstrap 2000 CI (resample test rows). Secondary: within-source AUC; recall@10%; USD on priced sessions only.
Bar: n_test>=150 and positives>=15 else INCONCLUSIVE. KEEP-as-signal if delta>0 and CI excludes 0 (low bound >0). Else INCONCLUSIVE/DROP (if CI covers 0 and point delta <=0.02 -> DROP). No other criteria.
