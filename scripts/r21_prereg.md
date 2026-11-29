# r21 prereg (written before code/run)
Hypothesis: a toolfail tier wired into `eval --toolfail`, reading only a frozen gzipped row snapshot (until/cutoff from
toolfail_split.json), reproduces the r1 gate result despite live-DB drift, deterministically.
Metric: recall@10% of first-in-session test failures, (tool,source) prior vs tfidf-LR (C=3, as r1), session-clustered bootstrap CI.
KEEP needs all: (1) LR recall@10% within r1 CI 0.683-0.736; (2) two tier runs give identical numbers AND match
scripts/toolfail_eval.py on the same snapshot; (3) default eval T1-T3 unchanged (0.229/0.320/0.554/0.146) and
report.json keys unchanged. Not an hours lever (r20 closed that lane); verdict is only "tier reproducible / retain-ready".
