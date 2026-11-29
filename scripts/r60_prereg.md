# r60 prereg (committed before any poteto latency query)
Hypothesis: the r51/r52 gain (MiniLM(ask)+len vs len alone, Spearman vs log1p per-ask latency) transfers to an
UNTOUCHED profile: poteto state.db, strict sources (gui/tui/desktop/local), non-cron/kanban, ask-time filters of r52.
Train = exactly r52/r51 tek train rows (clean filters, SNAP 1795984893, 148 sessions); alphas fixed base 10000 / var 10;
no re-selection. Test = all poteto strict asks (r52 `asks(m, False)`), exact text not in tek train. Off frozen split,
no labels, no retrain, ridge off-plugin. Feasibility count (scripts/r60_count.py): poteto strict asks ~431, sessions >=10.
Bar: Spearman delta (var - base) >= 0.05 and session-bootstrap (2000, seed 0) CI lower > 0 => KEEP (transfers).
CI lower <= 0 or delta < 0.05 => DROP/INCONCLUSIVE for the P12 cross-profile claim (tek-only). No test-set reuse.
