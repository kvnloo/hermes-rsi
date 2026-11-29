# r59 prereg (sizing, written before any outcome query; not harness split, T1-T3 untouched)
Data: tek state.db read-only (poteto/pc have 8/11 events, ignored), whole window to query time, all read_file rows.
Episode = read_file tool row whose content has "[Tool loop warning: same_tool_failure_warning; count=3" (hard stop = marker same_tool_failure_hard_stop at "[Tool loop", any tool_name read_file).
Q1 batch: episode's tool_call_id sits in an assistant message with >=3 read_file calls (parallel batch) vs fewer (sequential turns). Bar: batch share >=0.5 AND N>=20 -> "counts one parallel batch" structural finding (only then write PROPOSAL). Same for hard stops (N may be <20 -> descriptive).
Q2 cause: normalised error (digits->N, paths->P) top-1 share AND top path-dir family (first 4 path parts) share among loop episodes; baseline = same on non-loop read_file failures (error field present, no marker) same window. Bar: N>=30 episodes, dir-family top-1 share >=0.5 and >= baseline+0.2.
Q3 cost (secondary, upper bound): gap seconds from each hard stop row to next row of same session (any role); report median, sum; session end if none.
Q4 parentage: share of episode sessions whose parent_session_id (or source) is shared by >=5 episode sessions. Report only.
All data is one day (11-29) so no recurrence/cross-day claim. Missing field -> VOID, bars not loosened.
