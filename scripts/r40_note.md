# r40 note (date -u at start 2026-11-29T16:51Z): N211 months-scale pass, gate check

No experiment run. Gates (advisor-specified) before any prereg:
1. Already done elsewhere? The tek rsi-hourly observer has a "months" lane (runs/20261127-1925/B/brief-months.md,
   head-months.md; its LEDGER.md rows 100-105, 137 mention N211/months). Not duplicated or audited here.
2. Does allowed history reach back >30 days? NO. min(sessions.started_at), read-only mode=ro:
   tek 1795030851 (2026-11-18T19:40Z, 5337 sessions), poteto 1795040754 (about 11-18, 937 sessions),
   pc 1795321056 (about 11-22, 392 sessions). Sessions before 2026-10-30: 0 in tek and poteto (pc not counted,
   its minimum is later than that cutoff anyway).
   N211 asks for history back to ~2026-08 (AgentsView), which is outside the read list.
3. Not reached (gate 2 failed).
Conclusion: months-scale corrections cannot be mined from the sandbox-readable stores; the old stratum is empty.
Live decisions log: 153 rows, max ts 1795967388 (15:49Z), unchanged since r37.
The PR step of the N211 done-check (rsi/proposals PR) is NOT done and cannot be by this track (no push).
