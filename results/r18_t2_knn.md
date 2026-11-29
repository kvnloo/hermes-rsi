# r18: T2 k-NN vote vs nearest-centroid (frozen split)
Prereg: scripts/r18_t2_knn.py docstring, commit 0b4f654 (before run). Bar: diff >= +0.03, CI lower > 0. (Script has no abort; baseline reproduced so moot.)
Baseline reproduced: T2 top1 0.3196 (n=219 test corrections, 138 sessions, 3 seeds); eval also reproduced T1 0.229, T3 0.554/0.146.
Variant (predicted latent -> k nearest bank next-embeddings -> vote on bank mode labels):
k=15 0.230 (diff -0.090, CI -0.130..-0.049); k=5 0.257 (-0.062, -0.104..-0.020); k=30 0.233 (-0.087, -0.129..-0.042).
Verdict DROP: significantly worse; lands near the shipped context-kNN vote (0.237) and majority (0.183).
serve.py:60 already uses the centroid readout (argmax centers @ lat), so the live path is the better one tested; no proposal.
Scope: only the k-NN vote readout is closed; same-source restriction and recency weighting are untested.
Live decisions log unchanged (152 rows), so no A/B re-audit.
