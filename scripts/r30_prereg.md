# r30 prereg (written before any test-row evaluation; train-only mining in r30_run.py)
Hypothesis: a signature-shape rule list mined on TRAIN rows only (frozen split toolfail_split.json, r5_calls.pkl) catches
test tool_timeout calls beyond find_root. Shape key = (family, first command word after stripping cd/env/sudo, declared
timeout bucket none/<=120/>120, background flag). Families: scan, sleep_poll, ssh, job_script, other (r5 regexes).
Rule list: every train key with n>=15 and precision>=0.30 EXCLUDING keys whose commands match r5 find_root/mdfind.
Gates (counted before outcome): test fires <=1.0% of test calls; test rule hits >=20.
Arms: rule vs r1-style LR (tt_test_r5 recipe) fired on the same N test calls. Unit: all test calls; session bootstrap 2000.
Report: precision, hits, hours covered, false-nudge = 1-precision, hits excluding find_root.
KEEP: precision>=0.25 AND hits>=20 AND (rule hits - LR hits) CI lower>=0. DROP: precision<0.25 or diff CI upper<0.
INCONCLUSIVE: gate fail or otherwise.
