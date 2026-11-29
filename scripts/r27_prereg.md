# r27 prereg (written before outcome split)
Gate counts already seen: 0 approval_timeouts / 287 new kanban terminal calls after r23 end; r24 2/1504; r26 6/12165.
The rate drop is therefore KNOWN; it is the gate, not the result.

Q: where did detector-flagged kanban terminal approval timeouts go (deny / pass / other class / label drift / censoring)?
Population: source=kanban, tool=terminal, detector (tools.approval_detection.detect_dangerous_command) fires, ts <= now-3600, result row present.
Windows: OLD = frozen split test window (started >= cutoff, ts <= until); NEW = ts > until (whole post-snapshot).
V1 label drift: >=20% of flagged NEW calls with an unclaimed error-looking result head -> label drift; fixing the label is the round.
V2 censoring: flagged NEW calls with no result row <5%.
G denominator: >=200 flagged NEW calls.
Primary (exact, no bootstrap): outcome shares among flagged calls per window (timeout / deny text / pass / other class / unclaimed); Fisher exact on timeout share OLD vs NEW; per-day table; sensitivity excluding 11-28 20-23h.
Verdict: KEEP if timeout share falls (Fisher p<0.01) AND the loss lands in a named bucket (deny or pass); INCONCLUSIVE otherwise; label drift -> DROP and fix.
