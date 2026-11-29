# CURRENT PRIORITY ORDER (round 34, supersedes r28/r33 orderings)
1. P3 (log post-nudge cost with the decision; tiny, enables r7-style analysis)  2. P1 (randomized Sonnet/Opus pin on one gui-spawned subagent job; only route to cheaper-model safety)  3. P5 (batch-20 tool-result clear A/B, must log re-fetches)  4. P6 (hourly quota log)  P7 labels paused (r31: 293/300 labelled turns Opus). P2 withdrawn (r6).

# Tokenomics proposals (propose-only; nothing applied)

## P1. Randomized model pin on one gui-spawned subagent job (measurement need, not a savings claim)
- What: for one recurring delegator job, alternate child model Opus/Sonnet by coin flip, log the arm, and judge outcome by parent-side evidence (re-delegation, owner correction in the next message).
- Evidence: round 3. Opus subagents are the largest tek spend (~$4.2k notional/week; gui-spawned $3.2k). The observational Sonnet-vs-Opus comparison is INCONCLUSIVE: Sonnet appears only since 2026-11-27 19:00 UTC, from 3 cron jobs / 7 gui parents, and subagent end_reason carries no failure signal.
- Risk: some Sonnet runs may need re-delegation; cap at one job and a few days.
- Undo: remove the pin.

## P2 (WITHDRAWN by round 6: P2-only cap share 0.080, CI 0.071-0.089, under the 0.10 line; gui-only 0.11-0.135 is post hoc) was: cap terminal / session_search / kanban_show results at ~8k chars (head+tail, pointer to full output)
- Evidence: round 5. Tool results are 45-64% of re-read input-side tokens (tek Opus 5.5, 7d); an 8k cap on all tools removes ~20% (CI 0.19-0.21, upper bound, INCONCLUSIVE; 20% of tokens in compacted sessions unmeasured). A cap on ONLY these three tools removes about 0.07 of re-read tokens (about 36% of the all-tools figure; token-weighted from r5_reread_sink.json top-6 lists), under the round's own 10% DROP line, so this proposal is weak; read_file/skill_view excluded (re-fetch risk). Do not bring to Kevin until the compaction-aware ledger confirms.
- Risk: lost tail output causes re-runs and owner corrections (goal 3 not measurable offline). A/B on one job first.
- Undo: remove the cap setting.

## P3. Record post-nudge cost with the decision (measurement need)
- What: log call count and input-side tokens after a fired nudge (or at session end) in the rsi decisions table, so net value (extra tokens vs corrections avoided) can be computed.
- Evidence: round 7. Treat-fired kanban sessions run 6.75 more API calls (CI 4.8..8.8) than would-fire controls, ~0.4M input-side tokens per fire (lower bound), ~3.3 calls per covered kanban session (8% at full coverage). messages.token_count is empty, so tokens had to be reconstructed.
- Risk: none (logging only). Undo: drop the column.

## P1 addendum (round 11): outcome logging prerequisite
- What: pin by coin flip per child (or per parent, less contamination) on gui-spawned subagents and log the arm. Outcome readable today: child steered/stopped by the parent (the child's sessions.model_config holds the parent's subagent_id, which maps every steer/stop to a child). Add a parent verdict per child (accepted / steered / redone) for a cleaner outcome.
- Evidence: r11. gui Opus children steered 0.255 (parent-bootstrap CI 0.19-0.32, deff 2.8); 54 gui children/day; ruling out a x2 steered rate needs 4.3 days, x1.5 needs 17 days. Steers are a mixed signal (about a quarter correct a child error); re-delegation 1.3-4.5%; owner-next-message 0.57 is not failure.
- Risk: some Sonnet children need steering or redoing; cap to a few days and one job class. Undo: remove the pin.

## P4. Add a p threshold to the would-fire rule (fire only on top ~50% of p among evidence-missing turns)
- Evidence: round 13, frozen test hermes n=647: fires/catch 2.34 -> 1.82 (-24% vs random thinning, CI -37..-8%), catches retained 0.66; ~half the fires (~0.4M tokens each, r7 caveats) saved.
- Risk: loses ~34% of corrected turns' nudges; catch is a label, not proven prevention (goal 3 unmeasured). Run as a third arm, not a replacement.
- Undo: remove threshold.

## P5 (round 22, measurement need, not a saving claim): A/B an age-based tool-result clear, batched
- What: in tek Opus long sessions (subagent/gui/kanban), clear tool results >=2000 chars and >=20 calls old, in batches every ~20 calls (never per call), leaving a stub.
- Evidence: gross stale carry 0.324 (CI .31-.34) of carry tokens, late half; cache-aware batch net -0.055 at r17 write/read ratio 40, +0.10 at 20, +0.16 at 12.5 (share of carry read cost, ~41% of est. cost). Sign depends on the real write/read price; K=40 or S=8000 falls under the 0.25 bar.
- Risk: re-fetch of cleared output, Kevin corrections (goal 3 unmeasured offline), cache rewrite.
- Undo: remove the clearing setting. Needs Kevin; confirm the real cache price ratio first.

## P5 addendum (round 23)
Cache write/read break-even is ~33 (r22 arithmetic): P5 net is positive at list ratios 12.5 (5m) and 20 (1h); only the estimator 40 is negative. Quota weight is unmeasured offline; hourly quota series in rsi-hourly digests not yet tested.

## P5 addendum (round 25): re-fetch risk still unresolved
Literal detector: 27% of results P5 would clear (43% by size) are later referenced by a distinctive token; post hoc fixed version 24% (39% by size). Chance floor ~8%, control recall ~49%, all gates failed (VOID), so this neither supports nor withdraws P5. The A/B must log re-fetches of cleared results.

## P6 (round 24): keep an hourly quota history, if not already kept
- What: append ts, seat, weekly_used_pct, observed_pct_per_h from burn-pace/live.json to a tsv each hour (only if burn-pace does not already keep a history).
- Evidence: rsi-hourly has 0 numeric quota keys in 1345 digest/lane files (36 parse failures; positive control age_h found), and only 4 prose mentions of the field names. live.json is one overwritten snapshot, written by `burn-pace` on groot (not readable from here), so a history may exist there; unverified.
- Risk: tiny disk write. Undo: delete the line. Payoff: regress quota burn on cache_write vs cache_read, settling the sign left open in r22/P5. Caveat: quota is per seat and tek is only part of each seat, so the regression needs a validity gate.

## P7 (round 27, measurement need): label the ~1000 adapter-matched Nov18+ hermes turns over ~6 rounds, into a separate labels file
What: use the existing extract (velocity r8b: ~999 turns, tek 881) and `label --limit 3` per round into a separate labels file (not the frozen work dir) until ~1000 are labelled (~$1.7 at r1's ~$0.10/60-turn batch). Evidence: notes/r27.md (raw upper bound 4406; adapter-matched ~999 taken from velocity, not rerun). Why: only 55 Nov18+ hermes turns (11 cost-joined) exist now, so cost x correction-rate routing cannot be run. Risk: small judge spend; session cost excludes subagent children. Undo: delete the separate files.

## P7 addendum (round 31): pause label spend
300 labelled turns are 99.7% Opus; session cost tercile shows no >=0.15 correction association (r31). Further P7 labels cannot answer cheaper-model routing without the P1 randomized pin; stop labelling until P1 exists.

## P8 (round 37): pause or back off the RSI lab loop
- What: stop the back-to-back rounds, or rerun only after P3/P1/P5 land or new data accrues (failures lane gate: no r24_gate.py rerun before 2026-11-30 00:00Z).
- Evidence: tokenomics r28, r32, r34, r36, r37, velocity r35, r36 and failures r35, r36 are null rows; every offline lane is closed (r10, r11, r12, r16, r25, r26, r33, r35).
- Risk: none, the lab only loses idle rounds. Undo: restart the loop.
