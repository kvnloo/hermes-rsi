# r20 post hoc (scripts/r20_post.py, results/r20_post.txt; post hoc, subagent only, per advisor review)
Direct prompt size, no regression: 1-call subagent sessions (n=6) prompt/call median 24.7k; 2-8-call sessions (n=12) 42.1k
(IQR 37-50k, includes some growth). Late >40-call subagent: compacted/summary messages in 13 of 252 (5%); message-derived
assistant calls / api_call_count median 1.00. Prefix share of cache_read at assumed P: 30k 0.150, 42k 0.211, 50k 0.251, 93k 0.466.
Reading: true prefix is likely 25-42k, so share ~0.10-0.21 (< 0.25 bar); the fitted 93k is an intercept that absorbs
history plateau, not a prefix. Prefix-trim lane NOT supported; no PROPOSAL written. Fixed-prefix share of total late Opus
cost at 42k ~ 0.211*$922/$4757 = 4%.
