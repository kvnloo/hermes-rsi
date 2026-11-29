# r58 prereg (written before any held-out query)
Hypothesis: terminal same_tool_failure episodes recur with the same PRE-CALL signature (command text only), so a signature mined on early days recalls later episodes at a low flag rate.
Data: tek state.db (mode=ro, -wal lower bound), role='tool' tool_name='terminal'. Window end 2026-11-29 23:10Z.
Episode = tool row with 'same_tool_failure_warning; count=3'; rows in the same session within 15 s collapse to the first. Trigger call = that row's tool_call_id; its command comes from the assistant tool_calls JSON (arguments.command).
Signature (command only, exit code NOT in key): strip leading 'cd X &&', env assignments, sudo/time/nohup/timeout N; head = first token basename + first following non-flag token (if any; none for bash/sh/zsh). Lowercase.
Split: mine = timestamp < 2026-11-27 00:00Z (per-day count=3 rows seen first: 43 early, 58 later, pre-collapse); held-out = >= 2026-11-27 00:00Z. Never tuned on held-out.
Mined set: signatures of >=2 early episodes in >=2 distinct root sessions (root = follow parent_session_id).
Metric: held-out episode recall (trigger call matches mined set) vs flag rate = share of ALL held-out terminal calls matching the mined set. Baseline: random flag at the same rate gives recall = flag rate.
Bars (all must hold for KEEP): held-out episodes >= 30 (else INCONCLUSIVE); recall >= 0.30; flag rate <= 0.02; lift = recall/flag rate >= 5; matched episodes in >= 5 distinct root sessions.
Also report: per-day episode counts, root-session counts, exit-code label of matched episodes (descriptive only).
No proposal unless KEEP.
