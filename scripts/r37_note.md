# r37 null round (2026-11-29T15:50Z, date -u)
No experiment. Gate check only.
- data.db read with mode=ro&immutable=1 (plain mode=ro failed first with error 14 in this session): 153 rows, max ts 1795967388.96 (r36: 152). +1 row. Immutable read can miss un-checkpointed WAL rows, so 153 is a lower bound.
- Other tracks (r36): failures lane data-blocked until 2026-11-30 00:00Z; tokenomics sizing only. No movement on P1/P5/P6 seen.
- Not run: per-period coverage-ratio split (needs state.db probe + prereg); p7 labels not recounted (300 per r34).
