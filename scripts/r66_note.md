# r66 null round (prereg arithmetic, no experiment)
- Wake triggers: data.db 168 rows, fired 22 (immutable ro); tek raw post-SNAP user msgs 107/48 sessions.
- Strict count (scripts/r60_count.py, cron/kanban excluded, injected-prefix filtered, dedup, assistant reply follows): tek post-SNAP 57 asks / 10 sessions, poteto 0. Raw 107/48 overstates strict by ~2x asks, ~5x sessions.
- Required n, from r60 (408 asks/52 sessions -> bootstrap half-width ~0.11, CI -0.022..+0.200): half-width scales ~1/sqrt(sessions). Half-width 0.05 needs ~52*(0.11/0.05)^2 = ~250 sessions (~2000 asks). Even a bar of CI lower>0 with true delta 0.06 needs ~sessions where hw<0.06 => ~175 sessions.
- Rate since SNAP (~4.2h): ~13 strict asks/h, ~2.4 sessions/h => ~70-100h. The r65 "400 strict asks" wake is not enough (sessions, not asks, drive the CI). Revised wake: >=175 strict sessions (ETA ~2026-12-03) or fired>22 or PR #23 merge.
- Other tracks (r64/r65): nothing handed to velocity. Velocity ledger already covers time-to-done / turns-to-verified targets (7 hits).
