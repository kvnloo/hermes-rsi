# r11 prereg (written before any 11-28+ row was inspected; train texts read first)
Hypothesis: after the first blocked `python -c` terminal call in a kanban/subagent session, an immediate deny (message: "Find an alternative approach") leads to fewer further blocked pycmd calls than an approval timeout (message: "Do NOT retry... stop and wait").
Arms: first block type, deny vs timeout (r10 RX pycmd, DENY regexes). Unit: session. First block at assistant-message level; repeat = pycmd call in a LATER message with outcome deny/timeout.
Primary metric: repeat share per session, test window ts >= 2026-11-28. Bootstrap over sessions, 4000 draws.
Rule: KEEP if deny repeat share <= timeout share - 0.10 AND CI of diff excludes 0 AND >=25 sessions per arm. n gate failing => INCONCLUSIVE.
Survivorship check: share of sessions with any later terminal call, and repeat share among those.
Source confound: train (<11-28) includes kanban deny era (11-20..21); report by source x arm. If kanban-deny looks like subagent-deny the effect is message, not source.
Train look done before writing: deny text = "BLOCKED: ... script execution via -e/-c flag ... Find an alternative approach"; timeout text = "BLOCKED: Command timed out without user response. The user has NOT consented... Do NOT retry... Stop the current workflow and wait". Neither names a working pattern. Train pycmd calls: kanban 34 deny/14 timeout, subagent 83/27.
