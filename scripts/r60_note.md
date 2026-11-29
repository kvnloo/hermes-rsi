# r60 note
Prereg f5fc098 (before run), run c6bae00. Off frozen split, no labels, no retrain, ridge off-plugin. Poteto = first-use holdout (now used; any rescore must be declared reuse).
Train: r52 tek train 1211 asks/148 sessions, alphas fixed 10000/10. Test: poteto strict asks, unseen text: 408 asks / 52 sessions (count script said 431 with a looser reply rule), 1 gap row.
PRIMARY Spearman: len 0.159 -> MiniLM+len 0.220, delta +0.061, session-bootstrap CI -0.022..+0.200. Size bar (>=0.05) met, CI bar (lower>0) failed => INCONCLUSIVE.
Secondary (not prereg): nongap n407 delta +0.0615 CI -0.026..+0.201.
Reading: variant Spearman on poteto (0.220) ~ tek (0.212); delta shrank because len alone is 0.159 on poteto vs ~0 on tek. Not "transfers", not "fails to transfer". P12 stays tek-only.
Caveats: fired-nudge latency inflation on test sessions unchecked (22 fired rows total, small). Gate: data.db 165 rows, fired 22 (immutable, -wal unchecked); tek post-SNAP asks 26/9 sessions under r60_count filter (differs from r58's 45/37 filter); PROPOSALS/NORTHSTAR mtimes not checked.
Next: candidate B (recall@10% top-quartile latency on r53 rolling folds) or C (validate latency vs an outcome).
