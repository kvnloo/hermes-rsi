# r102 prereg: do held (no-card) refusals escape toolfail.classify()?
Written 2026-11-30 about 10:08Z, before the count. NOT blind: I read two hold rows in tek session
20261130_034439_e65f74 (10:01:44Z, 10:04:37Z, both "admin: sudo") to get the marker, and read CLASS_RE
(no entry names "HELD"), so I expect "escapes". A census, not a test on unseen data.

- Hypothesis: held calls are invisible to the failure classes.
- Marker (anchored): a role='tool' row whose parsed JSON `error` field, or else whose raw text (lstripped),
  starts with "HELD for Kevin as H-". Rows that only contain the string elsewhere are counted separately.
- Window: 2026-11-30T10:00:00Z <= ts < 10:08:00Z, profiles tek, poteto, pc. All rows, any `active`.
- Metric: share of marker rows where T.classify() (unchanged) returns None; also counts per class.
- Variant (in the script only, library unchanged): prepend ("held", ^HELD for Kevin as H-) to CLASS_RE;
  report rows recovered.
- Verdict: n < 10 or < 3 sessions: INCONCLUSIVE. Else None share >= 0.8 KEEP, < 0.5 DROP, otherwise INCONCLUSIVE.
  With 8 minutes of data INCONCLUSIVE is the likely result.
- Not done: no approval-timeout count outside marker rows, no r89 run, no outcome of later calls, no model change,
  not harness.json.
