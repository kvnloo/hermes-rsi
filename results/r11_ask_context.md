# Round 11: preceding ask as surrogate context

Command: scripts/r11_ask_context.py on work/velocity (frozen split; train 10306, test 647 turns, 219 positives, 230 sessions).
Raw: results/r11_ask_context.json. Pre-registered in results/r11_prereg.md (committed before the run).

| arm | attenuation (thr 0.5) | sens / spec | AUC | paired diff vs base (session bootstrap 95%) |
|---|---|---|---|---|
| base (r10 model) | 0.593 (reproduced) | 0.731 / 0.862 | 0.886 | n/a |
| + ask text + ask-next cosine + len (primary) | 0.607 | 0.731 / 0.876 | 0.884 | +0.014 (-0.028..+0.056) |
| + ask + reply (secondary, not A/B-usable) | 0.570 | 0.694 / 0.876 | 0.878 | -0.023 (-0.073..+0.028) |

Bar was >= 0.68 with CI lower > 0: not met (0.607, CI includes 0). Verdict DROP.
Days effect: n scales ~1/att^2, so 0.607 vs 0.593 moves the 79-92 days to roughly 75-88 (arithmetic, not rerun). Still outside 60.
Leak check: next text starts inside ask in 3.1% of test rows; ask == next in 2.5% (repeat asks, not label leakage).
Caveats: poteto-labelled test only; tek transfer unmeasured. Next: stop surrogate tuning; labelled outcomes or P5 as written.
