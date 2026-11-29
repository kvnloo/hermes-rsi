# r15: corrections-remaining-in-session target (frozen split, train-only fit)

Prereg (before run): target log1p(# labelled owner corrections in this+later turns of the session); ridge alpha=100 on base(ask,reply,tools)+hist+position vs hist+position baseline; Spearman on 647 test turns / 230 sessions, session bootstrap 1000; bar d>=0.05 and CI lower>0. Secondary: strict target (exclude this turn's own correction).

Result alpha=100: Spearman baseline 0.016 -> full 0.106, d +0.090 (CI +0.018..+0.170). Strict: 0.002 -> 0.117, d +0.114 (CI +0.035..+0.200). alpha 10/1000 agree (d 0.089-0.117).

Caveats: absolute rho ~0.11 (weak); test zero-remaining 41% vs train 14% (shift; 79 len-1 test sessions); baseline ~0, so gain = content (ask/reply/tools) vs nearly nothing; all hermes; one split; alpha not train-selected (3 values reported, all agree); target uses labelled corrections only.

Verdict KEEP (weak): a session-level risk signal exists above position+history. Not a deploy decision.
