# r50 prereg (committed before run)
H: session tool_call_count predicts session tokens (primary = input+output+cache_write) better than message_count/api_call_count baselines.
Data: tek+poteto+pc state.db (mode=ro), sessions with tokens>0. Subagent children (parent_session_id present in same db) rolled up into parent (tokens, tools, msgs summed) and dropped as rows. Off frozen split (r48: join infeasible); post-11-18 population. messages.token_count is empty, so session level (weaker than per-ask).
Metrics: Spearman rho (tool vs tokens), top-decile overlap (share of top-decile-token sessions also top-decile by tool count; chance 0.10). Secondaries: cache_read, estimated_cost_usd. Strata: source, model (largest).
Bar: PROXY VALID if pooled rho>=0.5 AND overlap>=0.30 AND rho>=0.4 in >=2 largest sources AND tool rho > message_count rho. Else weak -> close lane (DROP).
