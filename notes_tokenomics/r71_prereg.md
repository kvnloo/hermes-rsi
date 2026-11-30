# r71 prereg (post hoc to r70, same 132 waits, same data; committed before running)
H: weighting each tool_timeout wait (>=300 s, non-cron tek) by context position w = cumchars(at the calling assistant msg) / mean cumchars over that session's assistant msgs, capped at 3, raises r70 re-pay share of cache-write from 0.0401 to >= 0.05.
Same TTL 300 s, same numerator (inp+cr+cw)/api_call_count, same denominator 485.1M cache-write. Weight 1 must reproduce 19.46M / 0.0401 first.
Chars = length(content)+length(tool_calls) of active msgs by id order; proxy only (compaction not modelled; cumulative chars may overstate -> biases toward crossing).
Crossing means r70 DROP was fragile, NOT a PROPOSAL (absolute share of prompt tokens stays <0.002). Report both shares plus uncapped.
