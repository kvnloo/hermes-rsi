w = '/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/'
L = open(w + 'LEDGER.md').read().rstrip('\n').split('\n')
assert L[-1].startswith('| 50 ')
L[-1] = ('| 50 | 2026-11-29T20:20Z (date -u) | Session tool-call count is a valid token-rank proxy (in+out+cache_write) but not distinguishable from message_count (prereg 44f98a4, before run) | notes/r50.md, scripts/r50_run.py, results/r50.txt + final commit | session-level, 5190 sessions, off frozen split: Spearman tool 0.926 vs message_count 0.918 (bootstrap CI of diff 0.0075-0.0094, tiny; tool loses to msg in cron/gui/tui/Opus) vs api 0.888; top-decile overlap 0.763 (chance 0.10); priced-only cost_rho 0.918 (the 0.579 pooled was 543 zero-cost sessions); cheap models weak (Sonnet overlap 0.273, Haiku rho 0.624); cache_read = 96% of all tokens; 0 nested children/orphans (tek) | KEEP as proxy validation only (bar met; tool ~ session length, adds ~0 over message_count; no savings claim; advisor consulted before and after) | 2 (3 not offline) | single-ask sessions (oneshot, kanban): ask-time features vs real session tokens/USD, no proxy |')
open(w + 'LEDGER.md', 'w').write('\n'.join(L) + '\n')
open('/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/LEDGER.md', 'a').write(L[-1] + '\n')
n = open(w + 'notes/r50.md').read()
old = "Cache_read dominates tokens, which is why rho is high; USD cost tracks it poorly in kanban/oneshot (cost_rho 0.29/-0.11), so \"tokens\" here is not \"spend\"."
new = ("Addenda: cache_read is 96% of all tokens (measured, excluded from the primary metric). The pooled cost_rho 0.579 was an artifact of 543 zero-cost sessions: priced-only (4647) cost_rho 0.918. "
       "Paired bootstrap CI of rho_tool-rho_msg: 0.0075 to 0.0094 (tiny); tool loses to msg in cron, gui, tui, Opus. Cheap models weak (Sonnet top10 overlap 0.273, Haiku rho 0.624). Nested children / orphans: 0 / 0 in tek.")
assert old in n
open(w + 'notes/r50.md', 'w').write(n.replace(old, new))
