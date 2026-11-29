# r19 prereg (written before the r19_cold.py run; an earlier r19_coldjob.py total-cw concentration run was seen first and is NOT the test: top5 jobs 0.696 of cw vs 0.573 of runs, and total cw is not cold start)
Hypothesis: job identity explains the bimodal cold-start residual of late-half tek cron Opus sessions (r18).
Sample: cron, claude-opus-5-5, started_at in [1795336911.9, 1795953351.5] (pinned), late half by median, api_call_count>0; no-gap sessions (no assistant gap >300s). Cold = cache_write - appended (chars/3.5), tokens.
Metric: between-job share of variance of cold (eta^2, jobs with >=5 no-gap runs) with permutation null. Also tool_names hash and system_prompt_hash eta^2 (descriptive), jobs ranked by runs*median cold, top-3 share of late cron cache_write. Cross-run reuse: physics-agent <=2-call sessions cache_read (n reported).
Verdict map: eta2>=0.5 and perm p<0.01 KEEP; 0.25-0.5 INCONCLUSIVE; <0.25 DROP.
Honesty: this file written after r19_coldjob.py output seen, before r19_cold.py run.
