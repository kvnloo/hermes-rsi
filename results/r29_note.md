# r29 note
Prereg dd08d76 (committed before script), results 6a7bb77, post hoc (this commit). Poteto live log only, not frozen split, no tek claim.
Primary: join 150/152 (0.987, gate PASS); flips 0/150 (Wilson CI 0..0.025, bar 0.15 PASS); worst case with the 2 unjoined counted as flips 2/152 = 0.013. Logged-missing agreement 49/49 (CI 0.927..1.0); control 0/90, treat 0/60 (no post-nudge leakage).
Unjoined (both control, logged present, kind lookup): one tui session with 3299 msgs, 2329 compacted (the turn's calls are outside the window: last user msg after/at compaction); one kanban session whose last user message sits after the tool calls (2 user msgs). Failure direction would be L1->R0, i.e. a state.db reader overcounts "missing" ~1.3% of rows.
Post hoc negative control: only 31/150 joined rows have an earlier user turn (tui 21, kanban 5, gui 4, api 1); whole-session tools give 0 flips there too, so the turn window is NOT discriminated by this log (lookup kind includes terminal; nearly always satisfied). Window correctness rests on __init__.py:76 (s.tools reset per user message), read.
Mix: 91/150 kanban, 148/152 lookup kind. Transfer to tek interactive edit turns (r17/r23) is inferred, not tested.
Extends scripts/kanban_checks.py (r4, whole-session, control only).
