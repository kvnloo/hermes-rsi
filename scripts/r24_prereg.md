# r24 prereg (written before any outcome is computed for this window)
Step 0 (done, scripts/r24_gate.py): blind replication of r10 TOP3 shapes needs >=30 kanban+subagent terminal approval timeouts after r10 commit (2026-11-29T09:35:34Z, ts 1795944934). Count: 2 (tek 0, pc 2) of 1504 calls. Gate FAILED, r10 replication not run.

Fallback (this round): blind replication of the r5 `find_root` rule (find, no ssh/scp/rsync, rooted at /, ~, $HOME, /Users/<u>, /Users/<u>/workspace, /Users/<u>/.hermes; mdfind excluded because r5 post hoc showed it does not transfer) as a predictor of tool_timeout.
Window: calls with ts > 1795940847 (r5 last commit e9c1116, 2026-11-29T08:27:27Z) and ts <= now-1h, all three profiles, all calls (no first-in-session dedup), args truncated to 500 chars as in toolfail.extract, class = toolfail.classify.
Gate G (denominators only, counted before outcomes): rule fires >= 30 AND tool_timeout positives (any call) >= 30. Fail => VOID, report counts, no outcome.
Bars (r5 bars, unchanged): precision = hits/fires >= 0.25 with hits >= 10 => KEEP; CI (session bootstrap, 2000, seed 0) upper < 0.25 => DROP; else INCONCLUSIVE.
Also reported: recall of tool_timeout calls, hours covered (gap to result), base rate. Attribution/ranking only: r20 closed gate-as-nudge for hours.
Caveat: r5 read data to 08:27Z; r10/r22/r23 did not look at find; r23's window is not used for find.
