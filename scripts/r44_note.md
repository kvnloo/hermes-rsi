# r44 null round (gate check; advisor consulted before and after)

Live data.db: 155 rows (r43: 153), max ts 18:02:34Z, immutable read; -wal file absent (os.path.exists, 18:17Z).
Two new rows (17:57:20Z, 18:02:34Z); the third row printed is the old 15:49:48Z one. All three: control arm, fired 0,
evidence_present 1, platform=kanban, model=gpt-6.2-sol, mode 5, same guidance. r37 called the 15:49Z row "local session,
real use"; the platform field says kanban, so that read was wrong or incomplete. No arm-balance inference from 3 rows.
+2 rows does not unlock the A/B (outcome follow-up unmeasurable, P1 outcome logging not landed).

Candidate "T2 top1, full vs recent-train bank" gated and NOT run. In harness.py run(), T2's bank is the train corrections
and KMeans(N_MODES) is FIT ON THE BANK; true_mode = km.predict(test next-embedding). A different bank gives a different
partition and different true labels, so top1 is not comparable across arms. Freezing the clusters on the full bank does
not rescue it: the 0.320 is the jepa-mse T2 row (report.json: jepa-mse top1 0.3196, context kNN vote 0.2374, majority
0.1826), which scores latent vs cluster centres and never touches the bank, so the filter would be an exact no-op there;
only the context-kNN-vote baseline would move. T2 bank-recency lane closed.
Possible candidate r45, not gated: a T1 retrieval variant (same truth, bank filtered). Gate 2 unchecked (frozen_split not
read, train bank size/date distribution in a 13-day window unknown). Failures r41 did a different-matcher version (recent
0.128 vs all-months 0.087, CI -0.081..-0.005). Prereg first if tried.
