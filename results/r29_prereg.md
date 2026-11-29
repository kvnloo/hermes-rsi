# r29 prereg (committed before script exists)
H: the shipped evidence_present(tools, logged kind), with tools reconstructed from poteto state.db for the stopped turn, equals the logged evidence_present flag.
Data: data.db decisions (read-only immutable=1), 152 rows; decisions_logonly_pre_restart excluded. Not the frozen split; poteto only, no tek claim.
Reconstruction: tools = names of assistant tool_calls (active=1 or compacted=1) in the session with message timestamp > last user message with timestamp <= decision ts and timestamp <= decision ts (cut at the decision, so post-nudge calls cannot leak). Logged kind used per row (no re-prediction). Shipped evidence_present imported by AST from __init__.py.
Gate G: join rate (session found in state.db AND turn has >=1 assistant tool message in window) >= 0.90 of 152. If G fails the agreement result is VOID and join rate is the finding.
Primary: flip share = rows where reconstructed != logged, among joined; Wilson 95% CI; bar flip <= 0.15.
Also reported: 2x2 table, agreement within logged-missing rows (feeds r17/r23; bar >=0.85), flips by arm (treat-only flip pattern means window cut is off).
Consequence: pass -> r17/r23 evidence-missing units stand and P1 outcome reader may rely on state.db reconstruction; fail -> r17/r23 missing counts restated, P1 reads decision_events instead.
Clock-read time; r28 logged 14:30Z against 14:26Z clock (skew).
