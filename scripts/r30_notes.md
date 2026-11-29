# r30: tool_timeout shapes beyond find_root (prereg scripts/r30_prereg.md, commit 3266056, before test eval)
Train-only mining (key = tool, family, first command word cut at 30 chars, declared-timeout bucket, background; n>=15, prec>=0.30, find_root/mdfind excluded) yields ONE rule: terminal / other / `/Users/kvn/workspace/repos/age...` / timeout>120 / fg (train 7/22). It fires 0 times on the 47951 test calls (116 positives, 4.69 h). Gate (test hits >=20) FAILED -> VOID/INCONCLUSIVE, not loosened. Precision undefined; LR arm (N=0) not run. Frozen toolfail split, not harness.json; T1-T3 untouched.

## Post hoc positive control (train only, scripts/r30_control.py, no test rows)
Same miner WITHOUT the find_root exclusion still finds only that one rule: it cannot rediscover find_root (293 train rows, 88 hits, r5 prec 0.30), because the key lacks the root argument and the family regex puts every `ls`/`find` call in one huge, low-precision bucket (e.g. scan/ls 812 rows, 12 hits). So the miner is insensitive; the class beyond find_root is UNTESTED, not shown empty. Note: family regex order differs from r5 (ssh first).

## Next (advisor)
Rank train keys and take top K for ~0.5-1% train fire rate; add first path argument and normalise first word (basename, strip `timeout N`); count on train that it fires and rediscovers find_root before committing a prereg.
