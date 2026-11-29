# r15: corrections-remaining-in-session target (frozen split, train-only fit)

Primary (design fixed in the script docstring before the run, not in a prior commit): target log1p(# labelled owner corrections in this + later turns of the session); ridge alpha=100 on base(ask,reply,tools)+hist+position vs hist+position baseline; Spearman on 647 test turns / 230 sessions, session bootstrap 1000; bar d>=0.05 and CI lower>0. The target uses labels (not label-free).

Primary result: Spearman baseline 0.016 -> full 0.106, d +0.090 (CI +0.018..+0.170); alpha 10/1000 agree.

Post hoc (added after seeing the primary): strict target (drop this turn's own correction) d +0.114 (CI +0.035..+0.200). Controls added after advisor review (post hoc):
1. Length target (turns remaining): d +0.112 (CI +0.026..+0.212), as large as the corrections target, so the probe predicts length/session kind.
2. Length (log turns remaining) as a feature in both arms: d -0.030 (CI -0.065..+0.003); CI includes 0, so no signal beyond length. (Caveat: turns-remaining is hindsight, so rho 0.52 here is leakage; this control only shows the gain vanishes once length is known.)
3. Non-final turns (n 417, 151 sessions), target mean of later y: d -0.034 (CI -0.157..+0.096), no signal.

Other caveats: test zero-remaining 41% vs train 14% (shift; 79 single-turn test sessions); all hermes; one split.

Verdict DROP: the primary gain is session length/kind, not owner-correction risk.
