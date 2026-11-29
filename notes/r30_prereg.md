# r30 prereg (written before any label call)
Advisor point: batch 2 of the same shuffle only tests sampling noise. Open question from r29: is the 0.339->0.228 drop judge drift or population drift?
Hypothesis: the current `label` judge reproduces the frozen (Nov 20) labels, i.e. the drop is population, not judge.
Test: relabel 60 frozen hermes turns (seed-30 random sample of frozen hermes turns, separate dir work/p7_drift, frozen work dir untouched, md5 before/after) with `label --limit 1`.
Bars: agreement with frozen labels >= 0.85 AND |rate_new - rate_frozen| <= 0.10 on the same 60. Both pass = no judge drift (KEEP). Either fails = judge drift confounds r29 (pooled P7 must relabel everything with one judge).
Also: 2 more batches (limit 2) of the committed seed-29 order, items 181-300 from existing work/p7/pool_order.jsonl (no re-collect; keys asserted against r29_order.json). Descriptive only: cumulative rate on 300 with Wilson CI; no per-profile split (Turn has no profile field).
Right-censoring check: every Turn requires a human `next` message by construction, so session tails are excluded, not defaulted to 0. Total label calls: 3 batches.
Frozen md5 before: labels 612c9306c521fac14957873faff9004c, harness d5000dba9e1787764b69f6ac1c63cf3a, turns 6a02eb649d100aee89bc067a0946c478.
