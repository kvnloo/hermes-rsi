# r67 prereg (written before run)
H: at failures' frozen pooled 10% cut (r62_run m_pool, test split `te`, first-positive per (profile,sid,cls)), recall weighted by
session chars AFTER the flagged call (messages with timestamp > row ts, same profile/sid; chars = len(content)+len(tool_calls)+len(reasoning)
from state.db, mode=ro) is within 0.05 of count recall.
Scorer: m_pool only. Sanity gate: count recall must reproduce failures r65 test_split (0.711); else stop and report.
Bootstrap: session cluster, 500 draws, seed 1. Rule: DROP if |diff|<0.05 or CI includes 0; KEEP-lead if diff<=-0.05 and CI excludes 0
(gate misses expensive failures). Caveats: chars not billed tokens; test split reused r60-r63,r65; goal 3 unmeasured; weight is upper bound
(post-flag chars include normal work).
