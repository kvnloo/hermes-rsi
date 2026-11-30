# r112 rule (written before any computation)

Question: how many tek correction turns would a T1 / T2 external test need, and does work/p7 have them?
Zero spend: no labels bought, nothing scored on p7 (counts only). Not a gate on the model.

Future test statistics, fixed here:
- T1: per query, mean cosine of the latent's top-3 picks to the actual next message minus the same for the central
  control; seeds 0,1,2 averaged per query; session bootstrap; pass = CI95 lower > 0.
- T2: per query, latent top-1 mode hit (seeds averaged) minus majority-mode hit; same bootstrap and pass rule.

Required n: frozen test only. n = deff * (sd * (1.96 + 0.8416) / effect)^2 for 80% power, at the frozen effect and at
half of it, with deff = frozen session design effect (cluster bootstrap var / iid var) and deff = 1.

Available: tek p7 positives with non-empty next, deduplicated by ask text; distinct sessions. Expected if all 747
unlabelled tek pool turns are labelled: available * 1000 / 253.

Decision per metric, judged at HALF the frozen effect (shift allowance, r29/r30), frozen deff:
- required <= available now: preregister the p7 test next round.
- else required <= expected after labelling: label plan (3 batches per round).
- else DROP that metric's external-test lane.
The full-effect figure is reported but does not decide.
