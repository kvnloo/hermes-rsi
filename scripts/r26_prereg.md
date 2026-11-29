# r26 prereg (written before r26_run.py exists; r26_gate.py output seen: find_root 5 fires / 12067 r23 calls, tool_timeout 30 -> r5 replication VOID, not loosened)
Pivot: are the SLOW recurring classes decaying? (goal 4; tells whether a nudge/fix lane still has volume.)
Windows (frozen rows, no retrain): TEST = toolfail_rows.jsonl.gz rows with started>=cutoff (toolfail_split.json), ts<=until. NEW = r23_rows.jsonl.gz (sessions started after until). All sources, 3 profiles.
Metric: slow-class calls (cls in approval_timeout, tool_timeout) per 1000 calls, rate ratio NEW/TEST, session-cluster bootstrap 2000 draws (seed 0), percentile 95% CI.
Gate (counts only, before CI): >=30 slow-class calls in EACH window; else VOID.
Bar: KEEP "decayed" iff ratio <= 0.67 and CI upper < 1. KEEP "not decayed" iff CI lower > 0.67... reported as INCONCLUSIVE unless ratio CI excludes 1 (then reported as direction). Secondary (descriptive): per-class rate/1000 for each class, and by source for approval_timeout. No tuning after seeing output.
Caveat stated up front: windows differ in time of day/mix and in guard config (approval tier 30->10 min on 11-26 predates both); a drop is attribution of volume, not a cause.
