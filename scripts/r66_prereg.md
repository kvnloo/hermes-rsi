# r66 prereg (before computing durations)
H: the r65 ASSUMED per-class hours (approval_timeout 0.5 h, tool_timeout 0.10 h, guard classes 0.02 h) are within 2x of
measured medians. Measure = tool-result message ts minus the assistant call ts (same tool_call_id), all 3 profiles, all rows
(descriptive, no model). Also report gap result->next message (lower-bound extra loss for approval timeouts).
Bar: median within [0.5x, 2x] of assumed for each of the 3 groups => KEEP (weights ok); else DROP (weights wrong, report real
medians/totals). If result ts is not recoverable -> log as finding, no substitute weight. No model change, no PROPOSAL.
