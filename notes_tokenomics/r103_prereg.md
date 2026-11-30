# r103 prereg: is there a matched model arm from the 11-29 model-comparison job?

Hypothesis: sessions of kanban job `c1129-021034-fanout` hold the same task run under two or more models, giving the
matched arm that r3, r8, r31, r80, r82 lacked.

Population: sessions in tek, poteto, pc state.db (mode=ro) with a user message containing
`[aodl c1129-021034-fanout]` anywhere, plus all descendants by parent_session_id. Task = `t_[0-9a-f]{8}` taken from
the `# Kanban task` header; a child inherits its parent's task.

Metric: number of tasks with >=2 distinct non-null `sessions.model` values among sessions with `end_reason` set.
Bars: KEEP >=10 such tasks. DROP 0. Otherwise INCONCLUSIVE.

Secondary (descriptive, no bar): sessions started since 2026-11-29T08:10Z whose first user message is byte-identical
and which span >=2 models (catches test runs that do not carry the job tag).

Not blind: before this file, the final messages of four sessions (merge, check, and two cards outside the job) were
seen, all gpt-6.2-sol; the merge and check messages say no hosted model/effort combination qualified (tek's claim,
unverified). `sessions.model` is the session's own model, not a model under test called from inside it.
Census, not harness.json. No outcome or correction rate is estimated.
