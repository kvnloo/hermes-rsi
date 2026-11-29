# r59 prereg (written before run)
Already seen before writing: 87 tek sessions with a terminal count=3 marker, whole-session 44.3M in+out+cache_write tokens, $465 est. That is NOT loop cost.
Hypothesis: the terminal loop post-warning tail (messages after the count=3 row within the same turn, i.e. before the next user message) is a material share of those sessions' tokens.
Metric: tail chars/4 (proxy; messages.token_count checked first and used only if populated) as a share of session message chars/4, aggregated over episodes. Window end 2026-11-29 22:40Z, tek state.db read-only, -wal unreadable (lower bound). cache_read excluded.
Bar: DROP (no gate lever) if tail share < 1%; KEEP-lead if >= 5%; between is INCONCLUSIVE.
Caveat: pre-warning failed calls are not counted as waste (exit 1 with useful output).
