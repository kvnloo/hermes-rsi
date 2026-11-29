"""Round 6 bookkeeping: apply advisor-requested edits to notes/r6.md and PROPOSALS.md, append LEDGER row."""
R = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/"
p = R + "notes/r6.md"
s = open(p).read()
s = s.replace("(r5 frame, hard-coded; DB max-7d at r5 time)",
              "(hard-coded; computed this round as DB max(started_at)-7d, not stored by r5; the r5 reproduction below, 0.2004 vs 0.201 and 1624 vs 1626 plain sessions, is the evidence the frame matches)")
s = s.replace("- Early half agrees: P2 0.094 (CI 0.087-0.103), all-tools 0.191.",
              "- Early half was higher: P2 0.094 (CI 0.087-0.103, straddles 0.10, would read INCONCLUSIVE alone), all-tools 0.191. The verdict rests on the pre-registered late read.\n"
              "- Hole bound: skipped sessions are 10.5% of late tokens; compacted sessions are 23.0% of late tokens (27 sessions) and 12.5% of late tokens are used, so the hole is almost entirely compacted (~10.5pp), plain mismatch ~0. "
              "For the whole late half to reach 0.10 the hole needs a P2 share of 0.27 (0.19 against the CI upper end); highest measured group is gui/plain 0.135, compacted CI top 0.146 (scripts/reread_hole.py).\n"
              "- Post hoc: gui is the one source where P2 clears 0.10 (plain 0.135, compacted 0.111). gui is ~20% of tokens, so the fleet-wide effect is ~0.02; a gui-only cap is the only P2 variant with a case, and it is not pre-registered.")
s += "\nMore caveats: the 5.8k inactive-but-not-compacted rows are unverified and treated as pre-compaction context; the pre-registration was on disk before the run but committed after it (commit 6a5523d).\n"
open(p, "w").write(s)
p = R + "PROPOSALS.md"
s = open(p).read()
s = s.replace("## P2 (candidate, unsupported yet):",
              "## P2 (WITHDRAWN by round 6: P2-only cap share 0.080, CI 0.071-0.089, under the 0.10 line; gui-only 0.11-0.135 is post hoc) was:")
open(p, "w").write(s)
row = ("| 6 | 2026-11-29T08:50Z | A compaction-aware ledger with P2's cap (8k on terminal/session_search/kanban_show only) removes >=10% of tek Opus input-side token-calls | "
       "6a5523d + notes commit (scripts/reread_compact.py, reread_hole.py, notes/r6.md) | late-half P2 share: 0.10 line -> 0.080 (CI 0.071-0.089; early 0.094); "
       "all-tools 8k 0.193 (CI 0.182-0.204), r5 reproduced 0.2004 vs 0.201; 10.5% token hole would need 0.27 P2 share; gui-only 0.11-0.135 (post hoc, ~0.02 fleet-wide); gate gui/comp 1.05 early, 1.11 late | "
       "DROP (P2 withdrawn; re-read lane closed offline) | 2 (3 guardrail not offline) | r1 blocker: join labelled turns to cost (new labels on Nov18+ gui/local turns, <=3 batches) to predict cheaper-model-safe asks |\n")
open(R + "LEDGER.md", "a").write(row)
