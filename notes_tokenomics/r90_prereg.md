# r90 prereg (committed before the run)

Hypothesis: by assigned arm (all treat vs all control, fired or not), treat sessions make more assistant API calls
after the first plugin decision than control sessions. This checks r7 (fired vs would-fire, +6.75 calls) without
relying on the would-fire flag. Not run before in this lane (ledger grep); velocity r59 ran an arm comparison on
kanban re-dispatch only. NOT out of sample: includes r7's sessions. NOT harness.json; no model, no labels.

Data: poteto plugin data.db `decisions` (immutable=1, WAL skipped, lower bound), joined to tek/poteto/pc state.db
(mode=ro). Unit: session, first decision row. Exclude decisions newer than 6 h before the run (censoring).
Outcome (same as r7 post_calls): assistant messages with timestamp > decision ts.
Metric: mean(treat) - mean(control), session bootstrap 95% CI, 5000 draws, seed 90.
Expected ITT effect if r7 holds: 6.75 x (share of treat units whose first decision fired).
Power gate: if CI half-width > expected effect, verdict INCONCLUSIVE whatever the sign.
Else: KEEP (r7 supported) if CI lo > 0; DROP (r7 not supported at this size) if CI hi < expected; else INCONCLUSIVE.
Checks, reported only: units per arm; treat fired share vs control evidence_present=0 share; pre-decision calls diff
with CI; mixed-arm sessions count. Secondary, descriptive: units with decision after 2026-11-29T08:55Z (post r7),
and platform=kanban.
