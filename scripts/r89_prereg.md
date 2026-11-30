# r89 prereg: out-of-time replication of the r10 TOP3 command-shape rule (queued since r24)

Hypothesis (r10, unchanged): TOP3 = {cp_mv_rm, heredoc, pycmd} (regexes copied verbatim from shape_r10.py)
covers held-out kanban+subagent terminal approval_timeouts at >=0.40 with precision >=2x base.
Window: calls with assistant ts in (1795944934 = 2026-11-29T09:35:34Z, r10 commit, END]; END = run time - 3600 s
(r24 definition). Profiles tek, poteto, pc; state.db ro; active=1. Not the harness.json split.
Row = one unique (profile, call id) of such a call with >=1 tool result (deduped; shape_r10.py counted result rows);
label = ANY of its results has toolfail.classify == "approval_timeout"; wait = first result.
Gates (counts only, computed before any shape): >=30 unique timeouts (r24 bar, unchanged) AND >=10 sessions holding
them (session bootstrap needs it). Either fails => VOID: print counts only, compute no shape or outcome.
Scope: if fewer than 10 unique timeouts are outside pc, any verdict is a pc replication only.
Reruns: allowed only while VOID; bar 30 and the 3600 s lag do not move. The first gate-passing run is final; its END
is saved in the output and the script refuses to overwrite a non-VOID output.
Rule (r10, unchanged): KEEP if coverage>=0.40 AND precision>=2x window base AND session-bootstrap (2000, seed 10)
precision CI lower > base. DROP if precision CI upper < 2x base. Else INCONCLUSIVE. Nothing overrides the rule.
Descriptive only, no verdict weight: pycmd alone; per profile and source counts; sessions holding the timeouts and
largest session share; non-timeout fire share (volume baseline); summed wait hours (not de-duplicated); r10b table:
pycmd calls by kanban/subagent split timeout / immediate deny / other (r10b DENY regex).
Out-of-time replication, NOT blind. Seen before this file: r24_gate.py counts at 06:53Z (timeouts tek 4, poteto 1,
pc 24; 29 of 11097 result rows). r25 (about 11-29 13:00Z) printed shape x timeout tables for 11-20..now-1h, which
includes the first hours of this window (r24 then counted 2 timeouts after r10). r11-r13 and r72-r80 looked at
overlapping data for other questions. No TOP3 coverage or precision on this window is recorded in the notes read
(r25, r27, r79, r80). TOP3 was not a blind list in r10 and the shapes are probably the gate's own trigger patterns,
so KEEP is attribution (where timeouts sit), not a usable predictor (r10: 98% of fires pass).
Population changes inside or just before the window: kevin_header blocks appear 11-29 and take 60% of detector-flagged
kanban calls in r27's new window (possible pre-emption of prompts, unchecked); the auto-approve result marker fell
to ~0.3x (r75/r76/r80) while classified approval_timeout per terminal result held on tek (r80, ratio 1.03).
A KEEP changes no live thing; at most it adds a replication line to P6.

Amendment (made while VOID, no r89-window shape or outcome seen): title/docstring wording; a window override (4th
argument form) that only accepts END <= B and a different output file, used to check the post-gate code on r10's test
window (11-28 00:00Z .. B). Gates, rule and window of r89 unchanged.
