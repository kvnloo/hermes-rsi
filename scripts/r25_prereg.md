# r25 prereg (written before r25_refetch.py exists; committed before run)
Hypothesis: of tool results that r22's batch-20 clear (>=2000 chars, >=20 calls old at each 20-call batch) removes,
the later-referenced share is small: re-fetch cost (referenced results re-read once, carried to session end) is <= 20% of the batch gross saving (read-cost units, no write penalty).
Population: r22 late-half tek Opus sessions (same frame, T0 1795336911.917302, median split, +-20% call-count gate), active window only (compacted sessions: active rows only, noted).
Reference detector: distinctive tokens of a result (len>=8, containing digit, '/', '_' or '.', occurring in NO other message of the session before the clear point) that first appear in assistant content/tool_call args at a call after the clear point and in no assistant content/args before it. Referenced = >=1 such token.
Re-fetch cost = size of referenced result x remaining calls after first reference (upper bound: a reference is not a required re-fetch).
Metric: refetch/gross, session-bootstrap CI. Bar: <=0.20 -> KEEP (P5 survives re-fetch risk), else DROP.
Gates (VOID, not loosened): (1) batch gross share reproduces r22 0.253 +-0.02; (2) placebo (tokens vs a different random session's later assistant text) rate < 0.1 x real rate; (3) positive control: young results (age<20 at reference, referenced within 20 calls) reference rate >= 3x the cleared-results rate.
Not the harness split; goal 3 unmeasured.
