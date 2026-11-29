# r13 prereg (written before any run)
Hypothesis: among would-fire turns (predicted-mode evidence missing, current Select rule, replayed with the live evidence_present()), keeping only the top half by gate p gives fewer fires per labelled-correction catch than random thinning to the same fire count.
Data: frozen test (started >= harness cutoff), agent=hermes only (EVIDENCE_TOOLS use hermes tool names), labels.json (1 = correction). Model = current work-dir model.
Comparators: (A) current rule, all would-fire; (B) random thin to 50% (mean of 200 draws); (V) top-50% by p.
Metric: fires per catch = fires / corrected-among-fired. Guardrail: catches retained (V vs A). Paired bootstrap over turns, 1000 resamples.
KEEP: V fires/catch lower than B by >=10% relative with CI excluding 0 AND catches retained >= 0.60 of A.  DROP: CI includes 0 or diff <5%.  Else INCONCLUSIVE.
Tokens secondary: 0.4M input-side/fire (r7, n=12, poteto kanban only) x fires avoided.
