# Proposals (velocity)
**STATUS (r23): P5 as designed is WITHDRAWN (r17). P1 logging supports reading TREATED stops only (r20). Nothing here is approved.**
## P1 Log every stop attempt and an outcome (round 1)
- What: in rsi __init__.py on_pre_verify, log attempt>0 re-fires too (add attempt, session source, tools after the nudge); today only attempt 0 is logged.
- Evidence: results/r1_ab_audit.md. Treat sessions continued 17/17 (~4.9 tool turns), but the log cannot show if the check found anything.
- Risk: small log schema change. Undo: revert the insert.
## P2 Tighten the "lookup" evidence kind
- Evidence: all 58 treat decisions predicted "lookup", which read_file/terminal satisfy, so the gate fires but a trivial call clears it (16/17).
- Measure instead: task verified/reopened on kanban, human reply in gui/api_server, and run the same on tek.
## P3 Skip the nudge on turns with no tool calls (round 6)
- What: in on_pre_verify, do not fire when the turn made zero tool calls (pure chat/answer), or log them as a separate stratum.
- Evidence: r6: 91 of 160 evidence-missing tek/pc turns (57%) are zero-tool turns; there the nudge can only produce a lookup call after a plain answer. Outcome link unmeasured (r6 stratified RD ~0 either way).
- Risk: loses nudges on turns where the agent should have used tools but did not. Undo: revert the condition.

## P3 update (round 7): exemption not supported
- r7 (results/r7_p3.md): among labelled hermes evidence-missing turns, correction rate is 0.361 for zero-tool vs 0.296 for >=1-tool (diff +0.065, CI +0.009..+0.131), so skipping zero-tool turns does not raise fire precision.
- Keep only the "log zero-tool turns as a separate stratum" half, folded into P1. The cost rationale (nudge after a plain answer buys only a lookup call) is untested by r7.

## P4 Let `train` use unlabelled turns for the JEPA arms (round 8)
- What: in sidecar harness.load/run, train the JEPA world model on all extracted turns (target = MiniLM(next msg), no label needed); keep labelled-only for the correction classifier, bank, T2 modes and T3 gate. Add tek (hermes_state) to DEFAULT_SOURCES.
- Evidence: results/r8_jepa_refresh.md. Today `harness.load` drops unlabelled turns, so extract+train on fresh data is a no-op (label budget 180/round vs ~1000 new turns). With 841 unlabelled turns (tek 881 of 999) T1 jepa-mse +0.0047 (SE 0.003) vs same-seed baseline, +0.0046 (SE 0.0012) over a steps-matched control. Small; T3 gate is unaffected and is the real gap.
- Risk: JEPA sees data later than the frozen test, so retain-gate numbers need a re-frozen split. Undo: revert the load filter.
- Alternative: one-off labelling of ~17 batches (1000 turns) to refresh bank and classifier; paid model calls, needs Kevin's OK.

## P5 Move the A/B to tek with outcome logging (round 9)
- What: enable the rsi A/B (treat_fraction 0.5, session-hash arm) on tek interactive sources (97% of units are gui), plus P1 logging (attempt>0 re-fires, tools after the nudge, next human message id) so redirects can be read out. Stop rule: ~1950 evidence-missing units with a next human ask (79-92 days at the replayed 21-25/day), or day 60 and report the CI.
- Evidence: results/r9_power.md. poteto sees 0.71 evidence-missing decisions/day since 11-22 (~2700 days to power). Arm assignment is balanced per session (p=0.25), so no assignment fix. The MDE is an absolute 0.10 (a 38% relative cut); r4-r6 saw about 0 +/- 0.11; a true effect of 0.05 needs ~4x the days (~1 year), so this A/B only finds a big effect. A directly labelled outcome (no surrogate attenuation) would need ~319/arm, ~30 days: the surrogate is the main cost. Scope: on_pre_verify has no platform filter, so tek enablement also fires on kanban/subagent/cron stops (uncosted, no human outcome); needs a platform allowlist (new config, log-only elsewhere).
- Cost/risk: ~18 nudges/day x ~0.4M input tokens (poteto-derived estimate) = ~7M/day before caching; half of tek stops get extra tool turns (r1: ~5 per fire). Undo: treat_fraction 0 or enabled false.

## P5 addendum (round 10)
- Threshold tuning cannot shorten the 79-92 days (results/r10_attenuation.md): train-only threshold gives attenuation 0.584 vs 0.593, test-oracle best 0.600. A better surrogate or labelled outcomes are the only routes.

## P5 addendum (round 11)
- Adding the preceding ask (text + ask-next cosine) lifts surrogate attenuation 0.593 -> 0.607 (CI of diff -0.028..+0.056, bar 0.68), so tek A/B days-to-power only moves 79-92 -> 75-88 (results/r11_ask_context.md). A surrogate that also reads the reply is worse (0.570) and unusable for the A/B. Surrogate tuning is closed; remaining routes: labelled outcomes (~319/arm) or P5 as written.

## P1 addendum (round 12)
- Also log the draft message id and the nudge text shown (neither is stored; the nudge is only sometimes persisted as a user message). Then draft-vs-final change rate (r12: 4/12 treated fires, CI 0.10..0.65, one-arm) can be computed mechanically for both arms in the tek A/B. Evidence: results/r12_yield.md. Risk: small log schema change. Undo: revert the insert.

## P5 addendum (round 13)
- What: pre-register a session-level permutation test as the primary P5 analysis (unit-level tests not allowed) and size the stop rule at ~2200 evidence-missing units with a next human ask for 0.80 power (about 88-104 days at 21-25/day; 1950 units gives 0.76). Prefer a per-session outcome so unit-set differences between arms do not matter.
- Evidence: results/r13_aa_power.md. A/A on 191 real tek+pc units (78 sessions, 2000 reps): naive unit-level z false-positive rate 0.110 at alpha 0.05, cluster-robust 0.068, permutation 0.046 (by construction). Planted surrogate drop 0.0593: power 0.76 at 1950 units, 0.85 at 2500. Both bars passed inside Monte Carlo error; 2200 is interpolated.
- Risk: simulated from a small unit set; assumes constant surrogate attenuation and that the nudge does not change which units exist. Undo: documentation only, no live change.

## P1 addendum (round 14): tested patch
- What: apply wt/velocity `__init__.py` diff (commit in branch exp/velocity, see `git diff 5ede755 HEAD -- __init__.py`): new table `decision_events` logging the nudge text + draft tail at attempt 0 and a row per attempt>0 re-fire (tools run after the nudge, evidence-after flag, final tail), both keyed by (session_id, decision_ts). `decisions` schema is unchanged.
- Evidence: results/r14_p1_replay.md. Replay readable outcome 0/17 -> 17/17 fired stops; arm and decisions columns identical; migration tested on a copy. Hermes source says no pre_llm_call between attempts; ordering where one runs would give 0/17, so check first live rows after deploy.
- Scope: covers post-nudge behaviour of treated stops only; owner redirect still read from state.db. Draft tail logged, not a message id.
- Risk: one extra small insert per fire. Undo: revert the diff (table can stay).

## P5 addendum (r16, HOLD on the days figure)
- What: do not quote 88-104 days for the tek A/B. pre_verify fires only after file edits (hermes agent/turn_stop_gates.py:62), so only edit turns can be treated: 52 of the 238 evidence-missing units r9 rated (0.22), 132/493 sessions (0.27). Re-run the r9/r13 power on edit-only units before deploy.
- Evidence: results/r16_coverage.md. Hook logging is fine: 129/144 poteto editing sessions have a decision row (0.896, CI 0.834..0.941, post hoc).
- Risk: base rate on edit turns unknown; days likely several times longer. Undo: documentation only.

## P5 addendum (round 17): WITHDRAW as designed
- What: do not deploy the tek A/B as scoped (edit turns only, surrogate redirect outcome). Edit-only power: 60 units / 6.67 per day / 4 sessions per day, p1 0.217; 220 days (7-day window 180; r13-scaled 248; CI 119-312). Use the P1 draft-vs-final outcome (r12) in both arms instead; it needs no next human ask.
- Evidence: results/r17_edit_power.md. Corrects r16: edit share of rated units is 71/264 = 0.27 on r6b (r9's file), not 0.22 (r6_turns).
- Risk: 13 events, one 9-day window, attenuation reused from r9. Undo: documentation only.

## P1 addendum (round 20): one-arm reading only
- What: state in P1 that the decision_events log supports reading post-nudge behaviour of TREATED stops only. Same-session outcomes (draft-vs-final, re-edit of the stopped turn's files) are undefined in control: 0/32 control stops have any assistant message in the following 24h (treat 17/17), so a same-session re-edit rate is 0 by construction. A both-arm outcome must come from outside the stopped session (later session editing the same path, or task re-dispatch as in r4).
- Evidence: results/r20_reedit.md (prereg dabbacb, results 294ef39). Literal readability bar passed (32/32, 17/17) but vacuous.
- Risk: documentation only. Undo: none needed.

## P6 (round 24): Goal-1 metric is blocked on the PR #23 merge
- What: the Goal 1 metric (predictions HIT/total per day) cannot move while rsi/proposals PR #23 is unmerged: prediction clocks start at merge. Merge/decide PR #23 or redefine the metric.
- Evidence: results/r24_goal1_audit.md: 1 HIT / 4 resolved in 8 days, all 11-22..11-24; 0 resolved since PROPOSE-ONLY, ~42 open. Observer predictions, not the plugin.
- Risk: none (decision). Undo: n/a.

## P1 addendum (r29, 2026-11-29)
The P1 outcome reader may reconstruct evidence_present from state.db: 0/150 flips vs the logged flag (2/152 unjoined worst case; empty-window cases come from compacted sessions and mid-turn user messages, direction = overcounts missing). Cheaper and exact: also log the turn's tools list in the decisions row (the hook already has req["tools"]). Window logic is untested by this log (negative control 0 flips on 31 multi-turn rows).

## P9 (added r38): pause or reassign the velocity track
What: stop the velocity loop or reassign it. Evidence: rounds 34-37 null, r38 post hoc only; poteto decisions log 153 rows (no WAL file, read is complete), about 3 rows/day, last 11-29 15:49Z; edit-session coverage 102/114 = 0.895 (11-20..21) vs 28/31 = 0.903 (11-22..29), diff +0.008, CI -0.150..+0.103 (no detectable drop; a 15-point drop is not excluded). Risk: none to live system. Undo: restart the loop. Unblock path instead: P1 outcome logging on tek, amended P5, P6 PR #23.

## P10 (added r40): N211 months pass already exists; this track cannot add one
What: tell Kevin/orchestrator N211 was run once by the rsi-hourly observer (its LEDGER line 105, run 20261127-1925: 333 owner msgs 07-29..10-27 from groot state.db, 5 rules, 2 proposed). The lab-readable state.db files (tek/poteto/pc) start 2026-11-18, so no new months pass is possible here without a read-only path to groot's state.db or AgentsView. Open items: whether the 2 proposed rules landed in an rsi/proposals PR (done-check), and a precision audit of the TSV (candidate r41). Evidence: scripts/r40_note.md. Risk: none (decision). Undo: n/a.

## P10 amendment + P11 (added r42)
P10 correction: "this track cannot add a months pass" is stale for turns. work/velocity turns.jsonl reaches 2026-07-03 (r41); failures r41 ran a months-bank recall: all-months bank 0.087 vs last-13-day bank 0.128 (diff -0.041, CI -0.081..-0.005), so a bigger bank was not better. Only state.db (starts 11-18) stays unavailable.
P11: What: tell the observer (read-only for us) that its N211 TSV "333 owner msgs" includes >=125 harness injections (119 task-list, 6 bg-process) and 81 duplicates; clean-distinct is 127/333 = 0.381 (r41). Evidence: r41_audit.json. Not harmful to the 2 proposed rules: r42 checked all 8 cited msg ids and all 5 cited sessions; 8/8 are clean-distinct real owner messages in the cited sessions (7/8 contain the quoted content; #73664 is a real owner message but holds neither M2 quote). Risk: none (wording fix to observer ledger/brief). Undo: n/a.

## P12 (added r56, documentation only): ask-text latency ranker for tek (r49-r55)
- What: if Kevin wants a velocity signal on tek, rank asks by predicted wall-clock latency from ask text (MiniLM(ask)+length ridge). Shadow-log the predicted rank next to the real per-ask latency; no nudge, no live change.
- Evidence (ledger numbers only): absolute Spearman of MiniLM(ask)+len: r51 0.212 (n488 unseen), r53 per fold 0.223/0.248/0.192/0.274 (pooled 0.217). Delta vs length-only is +0.23..+0.25 but inflated by a wrong-sign one-feature baseline (-0.019; r53 folds -0.187..+0.092). Caveats: latency is wall-clock incl. idle gaps, not validated as time-to-done; tek only, off frozen split; r52 new-rows-only CI touches 0 (-0.004..0.441, n167); length baseline is weak; r55: the shipped JEPA latent adds nothing over MiniLM (-0.033), so this does not use the plugin model.
- Risk: none if shadow-only. Undo: delete the log.
- How to measure on tek: reuse the r51 metric (Spearman vs log1p latency, session-bootstrap CI) once >=100 post-SNAP (1795984893) asks over >=10 sessions exist; pass = CI lower >0. Does not lift P9 (pause/reassign stands).
