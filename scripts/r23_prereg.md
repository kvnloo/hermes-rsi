# r23 prereg (written before r23_reason.py is run)
Context: no quota time series exists (live.json is a snapshot; decisions/shadow have no used_pct), so the cache write/read
price-ratio question is closed without an experiment (P5 break-even ratio ~33; list-price 12.5/20 are below it).
Seen before prereg: whole-window sum(reasoning_tokens)/sum(output_tokens) over tek Opus sessions = 28.0M/105.5M = 0.266
(not split by half or source). The late-half and per-source numbers are unseen.
H: in late-half tek Opus sessions (started_at >= r17 T0 1795336911.9, model claude-opus-5-5, api_call_count>0, late = >= median start),
reasoning_tokens / output_tokens >= 0.25 pooled, AND implied reasoning cost share (share x output cost share, r17 prices) >= 5% of estimated cost.
Gate (void if fails): reasoning_tokens <= output_tokens in >=95% of sessions with output>0 (reasoning is a subset of output).
Control: OLS of cost on in/cr/cw/out/reason must give reason coefficient ~0 (reasoning not billed separately), else the cost share is wrong.
Report per source (subagent, gui, cron, kanban) pooled share and session-bootstrap CI (1000 draws). Not the harness split.
KEEP if both bars pass and the gate holds; DROP otherwise. No lever claim: this sizes reasoning, not whether it can be cut safely (goal 3 unmeasured).
