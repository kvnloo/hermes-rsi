# r87 amendment to the forward-test prereg (913f0e9), written with NO post-SNAP latency seen
Attempt 1 and 2 (06:1xZ 11-30) passed the old session gate and failed loading the encoder at the training fit:
`/Users/kvn/.cache/huggingface/hub` is absent (stat: FileNotFoundError; also absent under the poteto profile home).
No post-SNAP metric was computed; the holdout is unspent. Log: tracks/velocity/results/r87_attempt2.log.
Seen counts at END=1796019127: 343 unseen-text asks / 92 sessions; old primary 159 / 80; the 12 excluded sessions hold
184 asks. Old primary `local` user messages: 68, of which 60 start "You are one of 50 parallel verification " (scripted).
Closest measured analogue for n~160: r52 new_only n=167, delta 0.236, CI -0.004..0.441. r66's 55-session figure assumed
r51 density (488 asks / 37 sessions), so it understates the need here.
Amendment (supersedes the gate and population in r87_run.py):
- PRIMARY = gui/tui/desktop only (typed sources), non-straddling, not active in the last 30 min. `local` is descriptive.
- Gate: >=490 primary asks AND >=55 primary sessions; set a new END at the run, before any scoring, and commit it.
- Metric, bars, train rows and pipeline assert unchanged. One shot.
- Encoder must load offline first; no download by this lane.
