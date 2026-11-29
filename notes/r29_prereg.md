# r29 prereg (written before label call)
P7 batch 1 (rule 3 authorises label --limit 3; separate dir work/p7; frozen work/tokenomics untouched, md5 before/after).
Pool: extract from agentsview + hermes_state(tek,poteto,pc); keep turns whose key is not in frozen turns.jsonl. One seeded (seed 29) shuffle of the full pool, order committed (results/r29_order.json); first 180 labelled via label --limit 3.
Metric: judge correction rate on the 180 vs frozen-train base rate (Wilson CI on the new sample). Drift gate for later P7 analyses: drift if base rate is outside CI. Secondary: count with a cost join. No routing or savings claim.
