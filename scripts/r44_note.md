# r44 null round (gate check; advisor consulted before and after)

Live data.db: 155 rows (r43: 153), max ts 18:02:34Z (immutable read). Newest 3 rows: all control arm, fired 0,
evidence_present 1, platform kanban. +2 rows does not unlock the A/B (outcome follow-up unmeasurable, P1 outcome
logging not landed).

Candidate "T2 top1, full vs recent-train bank" gated and NOT run. In harness.py run(), T2's bank is the train
corrections and KMeans(N_MODES) is FIT ON THE BANK; true_mode = km.predict(test next-embedding). A different bank
therefore gives a different partition and different true labels, so top1 is not comparable across arms (different
label space and chance level). The latents are trained on all train regardless of bank.
A valid bank-recency test would use T1 (retrieval from the bank against the same truth). Failures r41 did a version
with a different matcher (recent 0.128 vs all-months 0.087, CI -0.081..-0.005); not repeated here. Frozen cutoff
2026-11-13 (harness.json) is temporal, so a T1 variant is feasible later: prereg first, fixed 13-day window,
size-matched random-k control, filter-off must reproduce baseline, session-clustered bootstrap.
