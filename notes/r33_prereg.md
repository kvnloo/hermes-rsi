# r33 prereg (written before any run of r33_retry.py; r16 left patch/execute_code loops untested)
Hypothesis: in tek Opus sessions, blind retries of failed patch/execute_code calls (same tool, args Jaccard >= 0.8 on
digit/hex-stripped token sets, no success of patch/execute_code/write_file in between; other tool calls do not break)
are >=5% of reconstructed input-side token-calls (r16 ledger, late half, same T0/split, K=3 primary, K=2 secondary).
Failure: patch result JSON has "error" key or success==false; execute_code result JSON status=="error".
Decision: KEEP >=5% with session-cluster bootstrap CI lower >=3%; DROP <2% or CI upper <3%; else INCONCLUSIVE.
Upper bound only. Tuning allowed on early half only. Not harness split; goal 3 not measurable offline.
