# r12 prereg (written before any number)
H: the predict path at the stop gate is not a cost problem. Metric: warm p95 latency of Bundle.predict on 300 frozen-test turns.
DROP (lane closed) if warm p95 < 500 ms (10% of the 5 s socket timeout) and 0 calls >= 5 s. Else examine the stage split.
Variant (rule 4): ask embedding precomputed at pre_llm_call so only the reply is encoded at the gate; interleaved pairs;
outputs must match (mode, quotes, p within 1e-4). KEEP the variant only if paired median saving >= 20% and 0 mismatches.
Latency is wall time, not tokens; the only goal-2/3 link is dropped decisions via timeout.
Nudge payload arithmetic: <=2 quotes x 220 chars + guidance ~300 tok x ~7 post-fire calls ~ 2k tok vs ~0.4M/fire (r7): ~0.5%.
