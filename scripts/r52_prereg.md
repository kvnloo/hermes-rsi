# r52 prereg (committed before any query)
Hypothesis: the r51 gain (MiniLM(ask)+len vs len alone, Spearman vs log1p latency) survives on the population a live
nudge feature would see, i.e. using only filters knowable at ask time.
r51 filters that depend on post-ask events (non-last ask, gap in 1790-1810 s, injection in window, absorbed duplicate
in window) are DROPPED. Kept: strict source (gui/tui/desktop/local), non-cron/kanban, not an injection, exact text not seen
earlier in session (ask-time dedup), has an assistant reply (needed to define the target).
Same snapshot SNAP=1795984893 (r51), same train rows and same test sessions as r51 (r51 clean construction, ridge refit
deterministic with r51 alphas base 10000 / var 10, no re-selection), no labels, off frozen split, off plugin.
Test population: ALL such asks (incl. last-of-session, injection windows, timeout-gap windows) in the r51 test sessions,
exact text unseen in r51 train. PRIMARY = that population. Reported separately: NEW subset = primary asks not in r51's
primary set (already-looked-at rows excluded), and the timeout-gap subset.
Bar (as r51): PRIMARY Spearman delta (var-base) >= 0.05 and session-bootstrap (2000, seed 0) CI lower > 0 => KEEP.
Else DROP/INCONCLUSIVE: nudge-feature idea closed. Forward test (asks after SNAP): gated by count, not run
(~20 min of post-SNAP data, below a 100 unseen asks / 10 sessions minimum).
