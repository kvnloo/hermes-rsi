# r66 null round (prereg arithmetic, no experiment)
- Wake triggers: data.db 168 rows, fired 22 (immutable ro); tek raw post-SNAP user msgs 107/48 sessions.
- Strict count (scripts/r60_count.py, cron/kanban excluded, injected-prefix filtered, dedup, assistant reply follows): tek post-SNAP 57 asks / 10 sessions, poteto 0. Raw 107/48 overstates strict by ~2x asks, ~5x sessions.
- Required n (corrected): the holdout is tek-only, so use tek's r51 delta 0.231, CI 0.124..0.328 (half-width ~0.10, 37 sessions), not r60's poteto 0.06. CI lower>0 at ~50% power needs ~25 sessions; ~80% power (hw ~0.082) ~55 sessions. Rate ~2.4 sessions/h => ~6h / ~20h. (r60 poteto-transfer delta 0.06 would need ~175 sessions; not this test.)
- Wake: >=55 strict post-SNAP tek sessions (~2026-12-01 00Z), or fired>22, or PR #23 merge. r65's 400-asks trigger superseded.
- Other tracks (r64/r65): nothing handed to velocity. time-to-done / turns-to-verified mentioned on 7 velocity rows (verdicts not re-read).
