# r17 prereg (written before r17_edit_power.py was run)

Question: how many days would the P5 tek A/B need if only edit turns (the only turns pre_verify can treat) are randomised?
Not on the frozen split. Data: work/velocity/r6_turns.jsonl, same filters as r9 (clean, not steer, tek/pc, probes dropped, bad days 11-20/21/29).

Edit unit = turn whose tools include patch or write_file (plugin MUTATION_TOOLS). Evidence-missing = not ev(tools, kind) after last edit.
Primary kind = "lookup" (as r9); sensitivity kind = "run". Unit counts only those with a next real human ask.

Fixed before running:
- Repro gate: must reproduce r16 (52 of 238 evidence-missing units with next ask are edit units; 241 edit units / 1311) and r9 main figures
  (attenuation 0.593, days 79-92). If not, stop and report.
- Attenuation held at 0.593 (not re-estimated; subset too small). Design effect from r9 ICC 0.066 with size-weighted cluster size measured on edit units; measured ICC reported as sensitivity only.
- MDE primary: absolute 0.10 on the surrogate-measured redirect rate, with p1 re-measured on edit evidence-missing units (r9 used 0.26). Relative 38% is a sensitivity.
- Rate: units/day over usable days, plus 7-day-window spread, plus exact (Clopper-Pearson) CI on p1 carried into n. Also report sessions/day.
- Verdict bands (as r9): <=60 days = P5 viable; 60-180 = marginal; >180 = P5 withdrawn as designed (edit-only A/B not worth running); next = P1 draft-vs-final outcome (r12), no next-ask needed.
- (appended after the run) Deviation: prereg named r6_turns.jsonl but r9 used r6b_turns.jsonl; r6 failed the r9 repro (166 vs 191 units), so r6b is primary and r6 a sensitivity. r16 counts reproduce on r6 (238/52, 241/1311), on r6b they are 264/71, 400/1569.
- r13 2200/1950 scaling reported as a secondary only; its simulation is not re-run.
