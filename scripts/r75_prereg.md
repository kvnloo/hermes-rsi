# r75 prereg (written before any r75 number)
Instrument check (done before prereg, on tek state.db last 3 d, 30k terminal results): tool results carry a structured JSON key
`approval` on ~6% of terminal calls ("Command was flagged (...) and auto-approved by smart approval" / "Command required approval
(...) and was approved by the user"); it occurs on tool_name=terminal only (7062/7062 over all time). Marker M = result JSON has key `approval`.
Hypothesis: the false terminal fires of the frozen r61 cut (0.33588) on the r73 fresh window (cls None, fire=1) are disproportionately gated-then-approved calls.
Metric: S_f = share of M among false terminal fires; S_b = share of M among non-fired terminal calls with cls None; lift = S_f/S_b. Session-bootstrap CI (2000 resamples, sessions).
Bars (fixed now): S_f >= 0.30 AND lift >= 2 -> KEEP (gated-approved is a material share of false fires: label noise / relabel candidate).
S_f <= 0.10 -> DROP (within-terminal signature is the lever). Otherwise INCONCLUSIVE.
Caveats: third use of the r73 window, descriptive only, nothing tuned; M is read from the result so it is post-hoc, not a pre-call feature; M does not make a fire "true" or save hours.
No model change, no PROPOSAL, no labels.
