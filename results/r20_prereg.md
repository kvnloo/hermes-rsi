# r20 prereg (committed before scripts/r20_reedit.py exists or runs)
Hypothesis: for the 49 poteto evidence-missing edit decisions (control 32, treat 17; work/velocity/data.db, evidence_present=0, n_changed>0), an outcome defined on the session after the stop, "the session re-edits (patch/write_file `path`) a file it edited in the stopped turn, in an assistant message after the decision ts, within 24h", is mechanically readable from state.db in BOTH arms with no next human message.
Metric (one): readable fraction per arm. Bar >= 0.90 in each arm (as r14).
Readable unit = (a) >=1 edited path recovered from patch/write_file tool_calls in the stopped turn (assistant messages after the last human message and at or before ts) AND (b) window uncensored: ts+24h <= newest message timestamp in poteto state.db.
Descriptive only (no effect claim): per-arm re-edit rate with exact Clopper-Pearson 95% CI. Nudge-induced re-edits count; evidence-present-after-stop is NOT an outcome (compliance by construction).
DROP if control arm < 0.90 -> P1 addendum: one-arm reading only. Not on the frozen split. No days-to-power estimate.
