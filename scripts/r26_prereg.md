# r26 prereg (written and committed before r26_early.py is run; r25_post.py logic reused unchanged except split half)
Advisor was rate-limited this round (no pre-run consultation); choice follows r25 "next".
Hypothesis: on the EARLY half of tek Opus sessions (started_at < median, same T0, +-20% call gate, active window only),
the corrected r25_post detector gives refetch/gross <= 0.20 (P5 survives re-fetch risk). Late half gave 0.359 (CI .332-.387).
Bar: refetch/gross <= 0.20 -> KEEP, else DROP. Expect DROP; the real question is replication of the late number.
Gates (VOID, not loosened): (1) placebo rate (other-session corpus) < 0.5 x real ref rate; (2) gross share of carry within 0.20-0.35 (r22 late 0.243-0.294 plausible range); (3) n_sessions >= 150.
Not harness split; goal 3 unmeasured; detector upper-bound-ish (reference != required re-fetch), chance matches ~8%.
