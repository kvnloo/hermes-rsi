# r40 note (date -u at start 2026-11-29T16:51Z): N211 months-scale pass, gate check

No experiment run. Gates (advisor-specified) before any prereg:
1. Already done elsewhere? YES. The tek rsi-hourly observer logged "N211 MONTHS PASS DONE (first)" in LEDGER.md line 105
   (run 20261127-1925): 333 owner messages 2026-07-29..10-27 from groot /workspace/hermes-home/state.db (the only
   pre-11-18 Hermes store), 51 sessions, 5 rules mined, 2 proposed with source session ids, 3 covered/held.
   Input file is readable: runs/20261127-1925/context/months-corrections.tsv (334 lines incl. header; msg_id,
   session_id, source, cst, text; pre-filtered by correction words so many rows are not corrections).
   LEDGER line 137 (later run) says "No months-scale pass (N211) this run", so it was run once, not repeated.
   I did not audit its 5 rules or whether the PR #23 / rsi/proposals done-check was met.
2. Does the lab-readable profile history reach back >30 days? NO for tek/poteto/pc state.db (read-only, mode=ro):
   min sessions.started_at tek 1795030851 (2026-11-18T19:40Z, 5337 sessions), poteto 1795040754 (about 11-18, 937),
   pc 1795321056 (about 11-22, 392); 0 sessions before 2026-10-30 in tek and poteto. The old stratum lives only in
   groot's store, which is outside this lab's read list, and in that observer TSV. work/velocity extracted turn
   range was not checked (it is derived from poteto state.db).
3. Not reached.
Conclusion: a fresh months-scale pass cannot be run from the lab's own stores, and one already exists from the
observer; the open question is its quality (not audited) and the done-check PR (not done by this track; no push).
Live decisions log: 153 rows, max ts 1795967388 (15:49Z), unchanged since r37.
r41 candidate if reassigned: audit the 333-row TSV with the r10/r11 redirect surrogate vs the observer's 5 rules
(precision of the 2 proposed rules; read-only, no labels).
