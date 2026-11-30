# r87 prereg: does the per-opportunity live_guard block rate fall after a session's first block?

Hypothesis: it does not fall materially. A session that has been blocked once keeps getting blocked at about the
same rate each time it touches the live checkout, so r86's extra repeats are not removed by the in-band hint.

Data: state.db (read only) of tek, poteto, pc through rsi_sidecar.toolfail (same classify()). Sessions with
started > toolfail_split.json "until" (2026-11-29T07:30Z), rows with ts <= 2026-11-30T06:00:00Z. Fresh to this
question; NOT the harness.json split. Snapshot saved to work/failures/r87_rows.jsonl.gz (not committed). No model change.

Opportunity: a terminal call whose full `command` or `workdir` argument contains ".hermes/hermes-agent".
Blocked: its class is live_guard. Any other outcome (pass or other failure) is not blocked.
Unit: (profile, sid) with a first live_guard block (any tool) and >=3 later opportunities with ts strictly later
than that block's ts. Opportunities are numbered k=1,2,... in ts order (stable for ties).
Per unit: a = blocked at k=1; b = share blocked over k=3..10.
Primary: d = mean(b - a) over units. 95% percentile CI, 2000 bootstrap resamples of units (= sessions), seed 87.

Verdict (fewer than 30 units: INCONCLUSIVE):
- DROP (rate falls; P10 closed): d <= -0.10 and CI hi < 0.
- KEEP (no material fall; P10 stays an A/B candidate): CI lo > -0.10.
- Otherwise INCONCLUSIVE. This is the last round on this thread in every case.

Known biases: units need >=3 later opportunities (survivors); k=1 includes immediate retries; a fall can come from
anything after the block, not only the hint.

Secondary (reported, not in verdict): block rate at each k=1..10 for units; first-opportunity block rate over all
sessions with an opportunity, and k=1 rate over all blocked sessions; per profile d; sensitivity dropping
other-failure rows from the opportunity list; share of units with a read_file/search_files call naming the live path
between the block and k=1; share of live_guard rows that are opportunities (definition coverage); of blocked
opportunities at k=1..10, how many have only file-read command heads (cat head tail sed grep rg ls find wc, plus cd),
a rough "read_file/search_files could replace it" count; live_guard rows x 4.6 s (r86 median) as a cost scale.

Cross-class control arm: not built (the blocked resource of the other guards has no definition I have checked).

Exposure disclosure: before this file I saw daily live_guard row and session counts per profile for this window
(11-29: pc 82/36, poteto 8/6, tek 50/28; 11-30: pc 114/59, poteto 50/27, tek 107/66). Earlier rounds (r73 on) may
have printed live_guard counts or recall for overlapping dates. No live-path opportunity or block share computed.
