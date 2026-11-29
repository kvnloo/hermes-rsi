# r48 prereg (feasibility count, no model, set before running)
Target: session span = last turn `started` minus first turn `started` (turns.jsonl has only per-turn start time; "done" proxied by last turn start, final turn duration excluded, idle gaps included).
Population: sessions with min(started) >= harness.json cutoff (same as r47_feas.py).
Usable as a prediction target if: >=100 sessions with >=2 turns AND no single bucket {<1m, 1-10m, 10-60m, 1-6h, >6h} holds >80% of those sessions.
Else DROP. Report n, median, IQR, share <1 min.
