# r83 prereg (written before any count)
Known beforehand: one sampled tek row shows a "[Tool loop warning: ...]" suffix after the result JSON.
toolfail.classify() does json.loads on the whole content; a suffix makes it fail and, since content starts
with "{", the row is left unlabelled. No counts have been run.

Hypothesis: suffix text makes classify() miss a material share of recurring failures.
Data: state.db (ro) tek, poteto, pc; role=tool, active=1, ts < 2026-11-30 05:30 UTC.
Baseline: classify(content). Variant: if json.loads fails and content (lstripped) starts with "{",
raw_decode the leading object and classify(json.dumps(object)). Nothing else changes.
Primary metric: R = rows labelled by variant but not baseline / rows labelled by baseline.
CI: bootstrap over (profile, session), 1000 draws, seed 1.
KEEP: R >= 0.10 and CI low > 0.05. DROP: CI high < 0.05. Else INCONCLUSIVE.
Reachability: needs only tens of recovered rows among thousands labelled, either way.
Secondary (descriptive): per class recovered/baseline; tool_timeout hours (call ts -> result ts, union of
intervals per session) baseline vs variant; share of recovered rows carrying "[Tool loop warning".
Check: 30 random recovered rows (seed 1) hand-read for wrong class.
If KEEP: propose the parse fix; model effect (retrain + eval) is a later round, not claimed here.
Not harness.json (label audit).
