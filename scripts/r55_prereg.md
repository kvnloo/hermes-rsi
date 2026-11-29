# r55 prereg (committed before any run)
Hypothesis: the shipped JEPA encoder latent (model 20261120-014223, trained on poteto only, so no tek leakage) of an ask-only input
[ask_emb, zeros(reply), zeros(tools[,hist])] + len ranks per-ask latency better than raw MiniLM(ask)+len (r51 var).
Setup: identical to r51/r52 primary (r51_run.py logic and filters, strict tek sources, last 20% sessions test,
alphas 1..1e4 via GroupKFold5, session bootstrap 2000, seed 0). SNAP is re-taken at run time; post-SNAP(r51) tek asks were 0 at r54, so n should match; n reported.
Arms: base = len; minilm = MiniLM+len (r51 var); jepa = latent s + len; jepa+minilm = both + len.
Metric: Spearman vs log1p latency on exact-unseen test asks. Bar: jepa - minilm >= +0.05 with CI lower > 0 => KEEP; otherwise DROP (jepa not better than raw).
Also report jepa - base. Caveat declared: reply/tool slots are zero (out-of-distribution input for the encoder).
