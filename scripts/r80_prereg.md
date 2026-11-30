# r80 prereg (written before any number; descriptive, outside harness.json)
Q: Is the gating/approval class still alive after the r75 marker drop? Per profile (tek primary; poteto, pc reported), terminal tool results in state.db (ro), active=1.
gate = result JSON has key `approval` OR content matches `timed out without user response`. gate rate = gate/terminal results. timeout share = timeout/gate.
Windows (UTC): earlier 11-23..11-28 inclusive, recent 11-29 00:00Z .. now. Ratio = recent rate / earlier rate; 95% CI by session bootstrap (2000).
KEEP "collapsed": ratio <= 0.25 and CI upper < 0.5. DROP "alive": ratio >= 0.75. Else INCONCLUSIVE. Also INCONCLUSIVE if tek recent terminal results < 1500.
Report separately: approval_timeout count/day per profile. 11-29 is a Sunday, so the rate (not the count) is the claim.
If collapsed: PROPOSALS status line, move to tool_timeout. If alive: P3/P5 stay the lever.
