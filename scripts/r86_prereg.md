# r86 prereg: does the live_guard block's own "Next:" hint stop repeat blocks?

Hypothesis: after the first live_guard block in a session, the same class blocks that session again more often
than for other instant guard classes (kevin_header, sysgraph_guard, leave_no_trace) after their first block.

Data: frozen work/failures/toolfail_rows.jsonl.gz, test side of toolfail_split.json (ts <= until, started >= cutoff).
This is NOT the harness.json split. No model change.

Unit: (profile, sid, class) first block. Several classes in one session give several units.
Window: the next 20 rows of that session whose ts is strictly later than the first block's ts (calls issued in the
same assistant turn are excluded: the agent had not seen the error). Rows ordered by ts.
Primary: share of units with >=1 same-class block in the window; live_guard minus pooled control, profile-stratified
(per profile difference, weighted by live_guard unit count; only profiles with >=10 units in both groups).
CI: 2000 bootstrap resamples of sessions, seed 86, 95% percentile.
KEEP: diff >= +0.10 and CI lo > 0 and every included profile's diff > 0.
DROP: CI hi < +0.10. Otherwise INCONCLUSIVE. No included profile: INCONCLUSIVE.

Secondary (reported, not in verdict): per profile and per control class shares; same primary restricted to units with
>=20 later rows; rows and seconds from first block to next later row with cls None (median); mean later rows per group.

Exposure disclosure: before this file I saw live_guard test counts (297 rows, 136 sessions, so repeats exist) and
possibly test-side error/argument examples (look.py was not split-filtered). Repeat shares, controls: not computed.

If KEEP: proposal is one skill line restating the guard's own sanctioned path (read_file; independent checkout).
No allowlist widening or workaround.
