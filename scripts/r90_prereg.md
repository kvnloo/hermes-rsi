# r90 prereg: headroom sleep rule as a tool_timeout predictor (queued by r88)
First, outside this experiment: the queued r89 rerun (2026-11-30 07:02:53Z) was VOID again (29 unique approval
timeouts, bar 30; 29 sessions; 5 outside pc; end 1796018571.13). Not polled again this round.

Hypothesis: a foreground terminal call with a literal straight-line sleep total >= f x its time limit AND a later
non-sleep command ends in tool_timeout often enough, with enough coverage, to justify a pre-call nudge.
Window: toolfail_split.json (not harness.json). Parser, join and limit = r88 (limit = call `timeout`, else 180 s,
inferred). Later command = a non-sleep command segment after the last sleep segment, outside quotes/heredocs.
f: chosen on TRAIN only from {0.5,0.6,0.7,0.8,0.9}: among f whose train fires x (test terminal / train terminal)
>= 40, the highest train precision (tie: larger f). If none is eligible, f = 0.5 and the gate decides.
Order: check -> commit -> train -> counts (test fires and positives, not joined) -> score only if fires >= 40,
else INCONCLUSIVE unscored. One pass; f and grid do not change after train is seen.
KEEP (r88 bars): precision >= 0.70 AND coverage of first tool_timeout per session >= 0.10; otherwise DROP. Point
estimates decide; session-bootstrap CIs (2000, seed 90) reported.
Baselines (reported): all straight sleeps with a later command; frozen r61-style pooled LR top-N at the same N.
No hours claim from any outcome. KEEP feeds only a nudge candidate P11 reworded to headroom.

Already seen: r88 test sum/limit p50 0.139, p90 0.85, p99 0.983, max 0.992 (all foreground literal sleeps, not
this subset); train p50 0.225, p90 0.90; r88 test counts 0 over-limit, 398 under-limit straight sleeps, 96 first
positives, 116 positives; r5 family hours (train sleep/poll/wait 6.3 of 36.7 h); r84 hand read; r81; r31. No
sleep-ratio x outcome join has been viewed.

Parser check (before commit): 10 train LATER and 10 NOLATER commands printed, outcomes hidden: all read correct
(long ones read only by head and tail). LATER 3662 train calls, NOLATER 21. No fix made.
