# Round 11 pre-registration (written before the variant is run)

Hypothesis: adding the PRECEDING ASK as context to the redirect surrogate (next-message text model of r5/r9/r10) raises
test attenuation (sens+spec-1, threshold 0.5) from the r9/r10 value 0.593 to >= 0.68, which would cut tek A/B days-to-power
from 79-92 toward the 60-day target.

- Baseline: r10 model unchanged (word 1-2 + char_wb 2-5 TF-IDF of next[:1500], LR C=3 balanced), thr 0.5. Must reproduce 0.593; else stop.
- Variant (one only): same features + word 1-2 TF-IDF of ask[:1500] (fit on train asks) + cosine(ask, next) in a shared word
  TF-IDF space (fit on train asks+next) + log length of next. No reply text (the nudge changes the reply; the surrogate must not read it).
- Fit on train (started < cutoff) only; frozen test (started >= cutoff); threshold fixed 0.5 (r10: flat).
- Metric: test attenuation; paired session bootstrap (4000, seed 0) CI of variant - baseline.
- KEEP iff variant attenuation >= 0.68 AND CI lower bound > 0. Otherwise DROP/INCONCLUSIVE and surrogate tuning stops
  (next: labelled outcomes or P5 as written).
- Days: translate attenuation via r9 formula n_arm(0.10*att)*design_effect (deff 1.0 + (cluster-1)*ICC from r9: use r9_power output
  design effect) / rate -> report days.
- Secondary (not usable for the A/B readout): ask+reply variant.
- Leak check: label judge saw ask/reply/next; ask text is the user's preceding message, not the next message. Check that
  `ask` is never a substring-copy of `next` in more than a small share of rows and report it.
- Caveat: measured on poteto-labelled test turns; transfer to tek unmeasured.
