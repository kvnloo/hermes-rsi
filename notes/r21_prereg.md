# r21 prereg (written before any following-turn tool count was read)
Why: state.db cost cannot be joined to the frozen split (only 55 labelled turns are on/after 2026-11-18; r1). So the cost of a
correction is measured in tool calls inside turns.jsonl, not tokens. Calls are not tokens; test turns are pre-Nov-18 sources,
r7's fire cost is poteto kanban (n=12).
Hypothesis: at the shipped would-fire rule, a fire costs more tool calls than the correction it can prevent would have cost.
Fire cost per catch = fires/catch x r7 tool results per fire (6.92) = about 2.34 x 6.92 = 16.2 (use the run's fires/catch).
Benefit per catch (generous: every catch prevents the correction, the whole following turn is rework) = mean len(tools) of the next
turn in the same sid (the turn whose ask == this turn's `next`) after a corrected would-fire test turn.
Populations: primary = hermes test turns with evidence_present false (ev="run", r14 allrun: 103 would-fire / 44 catches), y=1.
Secondary = all positives in test (219). Sid-cluster bootstrap 2000, mean.
Rule (one-sided): DROP (gate call-negative even under gate-favouring assumptions; write a proposal) iff primary CI upper < bar.
Otherwise INCONCLUSIVE. Never KEEP.
Validity: following-turn coverage among primary catches >= 0.70 else void. Last-user-message corrections have no following turn
(survivor bias), reported.

## Result (scripts/r21_rework.py, results/r21_rework.json)
VALID GATE FAILED: following-turn coverage of primary catches 0.50 (18/36) < 0.70 prereg => void. Would-fire count was 81/36 (fires/catch 2.25, bar 15.6), not the 103/44 quoted from r14 (not reconciled).
For the record: mean next-turn tools after a would-fire catch 7.2 (CI 3.1-12.5, 15 sids); all 219 positives 9.0 (CI 7.4-10.8, coverage 0.60); uncorrected controls 12.4 (CI 10.8-14.2, coverage 0.65). Following turn exists only if Kevin messaged again (survivor bias). Point estimate is under the bar, but void.
Post-review: 81/36 is r14 allrun (103/44 was r13 row, a different rule). Test has 230 sessions in 647 turns, so following-turn coverage ceiling is ~0.645 and the 0.70 gate was unreachable on this split: proxy closed here. Uncorrected following turns are larger (12.4) than corrected (9.0), so "following turn" does not isolate rework.
