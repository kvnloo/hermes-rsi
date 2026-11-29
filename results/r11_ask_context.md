# Round 11: preceding ask as surrogate context

Command: scripts/r11_ask_context.py on work/velocity (frozen split; train 10306, test 647 turns, 219 positives, 230 sessions).
Raw: results/r11_ask_context.json. Pre-registered in results/r11_prereg.md (committed before the run).

| arm | attenuation (thr 0.5) | sens / spec | AUC | paired diff vs base (session bootstrap 95%) |
|---|---|---|---|---|
| base (r10 model) | 0.593 (reproduced) | 0.731 / 0.862 | 0.886 | n/a |
| + ask text + ask-next cosine + len (primary) | 0.607 | 0.731 / 0.876 | 0.884 | +0.014 (-0.028..+0.056) |
| + ask + reply (secondary, not A/B-usable) | 0.570 | 0.694 / 0.876 | 0.878 | -0.023 (-0.073..+0.028) |

Bar was >= 0.68 with CI lower > 0: not met (0.607, CI includes 0). Verdict DROP, not INCONCLUSIVE: the bar needs a paired gain of +0.087 and the CI upper bound is +0.056, so the interval excludes the bar.
Days (r9 n_arm formula, p1 0.26, d 0.10, same ICC/design effect/rate): ratio 0.952 at 0.607 -> 75-88 days (from 79-92); at the CI upper end (att ~0.649) ratio 0.827 -> 65-76 days. Both still above 60.
Leak check: next text starts inside ask in 3.1% of test rows; ask == next in 2.5% (16 rows; 11 of 16 labelled correction=1 vs 34% base, so ask==next rows are a data quirk that could only help the variant, which still missed).
Caveats: poteto-labelled test only; tek transfer unmeasured. Next: stop surrogate tuning; labelled outcomes or P5 as written.
