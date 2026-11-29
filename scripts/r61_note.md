# r61 note
Prereg 647241a (before run). tek strict asks n1715/185 sessions, 466 redirect events (surrogate thr0.5, precision ~0.73 on r5 test).
PRIMARY within-session len-adjusted Spearman(latency, next-msg redirect) +0.011, session-bootstrap CI -0.041..+0.058; raw +0.010. KEEP bar (>=+0.05, lower>0) failed; DROP bar (upper<0.05) missed by 0.008 => INCONCLUSIVE, effectively null: any effect is <=0.06.
Reading: per-ask latency (and so P12 latency ranker) does not predict redirects at the next message; P12 not supported as a goal-3 lever. Caveat: surrogate noise attenuates; redirect label is a proxy; reused r51-r60 rows; post-SNAP 63 asks untouched.
Gate: data.db 167 rows fired 22 (immutable, -wal unchecked); r60 time was approx and ran ahead of real clock.
