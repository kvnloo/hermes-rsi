# r63 prereg (committed alone before r63_run.py exists)
Seen before this prereg: r62 test-split numbers for tool_timeout (n=96): pooled@k 0.521 (50 hits), OVR-alone@k 0.656 (63), OVR@k/2 0.510 (49), max-fusion 0.573. So the test split is NOT fresh for the OVR head.
Train-only power gate (scripts/r63_cv.py, GroupKFold-5 by session, 165182 dedup rows, 352 tt first-pos, 95% of them tool=terminal), variant vs pooled at equal total fires k+e, k=10%:
 e=1%: tt 0.509->0.591; e=2%: 0.523->0.636; e=3%: 0.545->0.668; e=5%: 0.577->0.713. Pooled first-pos recall cost: -0.007/-0.014/-0.023/-0.042.
Choice, from train only: e = 2% of dedup rows (first e where CV gain >= +0.10).
Hypothesis: pooled LR top-k (k=10%) plus e=2% extra fires chosen by the tool_timeout OVR head, restricted to tool=="terminal" rows outside the pooled top-k, beats pooled LR alone at the SAME total fires k+e on tool_timeout first-position recall.
Models: identical to r62 (frozen train rows, tfidf char_wb 2-4, C=3, balanced). Tie-safe lexsort top-k in both arms.
Eval: frozen test split (first-in-session positives + all negatives, same first() as r62). Paired session-cluster bootstrap, 500, seed 1.
Primary: tool_timeout recall delta (variant - pooled@k+e).
Guards: pooled first-pos recall drop <= 0.03; approval_timeout drop <= 0.05.
KEEP: delta >= +0.08 AND CI lower > 0 AND guards hold, with the verdict capped "test split not fresh, ranking only, no PROPOSAL". DROP: CI upper < 0.04 or a guard fails. Else INCONCLUSIVE.
Report-only: hits per extra fire (OVR slots vs pooled slots k..k+e), false-nudge share, r23+r60 pooled secondary (not fresh for pooled; r60 pooled seen). Fresh window: none newer than r60 is available in work/, so none claimed.
Sidecar untouched, no retrain of shipped model, T2/T3 not run.
