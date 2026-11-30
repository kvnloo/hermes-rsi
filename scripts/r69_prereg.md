# r69 prereg (written before run)
Hypothesis: at the frozen pooled LR top-10% cut (same model/cut as r65), hours-weighted first-pos recall is within 0.05 of count recall when each positive is weighted by its OWN measured call-to-result duration (replaces the r65 ASSUMED weights that r66-r68 rejected). Goal 4. No model change, no refit.
Primary weight: measured per-call duration (result ts - call ts, hours) from the profile state.db (mode=ro), all classes incl. guards (guards ~0 h, measured latency; retry cost unmeasured, so guard weight is a lower bound). Rows with no matching result ts: weight 0, count reported.
Sensitivity (named now, not chosen after): "config" = approval 0.168 h, tool_timeout 0.05 h, other 0.02 h (r66 medians); "guards0.02" = measured for approval/tt, 0.02 for guards; "equal" = count.
Primary window: test split (reused in r60-r63, r65: measurement, not selection). Secondary: r23+r60 (reported, same verdict rule applied separately).
Bar (POINT estimate, per r65 lesson): KEEP if |weighted - count| <= 0.05 on BOTH windows under primary; DROP if either exceeds 0.05; CI (session bootstrap 500) reported only, not in the rule.
Wording: result is "hours at risk covered by the cut", not hours saved.
