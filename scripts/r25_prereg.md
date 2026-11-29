# r25 prereg (written before any outcome code is run)
Hypothesis: within the same source, a terminal call shaped as running a script file (`python x.py`, `bash x.sh`, `node x.js`, no -c/-e, no heredoc) is approval-timed-out at a lower rate than a `python -c` call or a heredoc call. Whole window 2026-11-20..now-1h, kanban and subagent separately, all terminal calls (not only after a timeout). Post hoc w.r.t. r10-r12 (shapes known), not the frozen split; proposal evidence for P6/P7.
Shapes (ordered, on the full command): pyc = r11 PY regex; heredoc = `<<` followed by a delimiter; sfile = `(python3?|bash|sh|node) [flags] <path ending .py/.sh/.js>` and not pyc/heredoc; other.
Outcome per call: timeout = toolfail classify approval_timeout; deny = BLOCKED text matching r11 DENY regex; else ok.
Unit = first call of each shape per session (first-in-session). CI = bootstrap over sessions (2000 resamples, seed 25, 95%). Report timeout rate per shape and difference (pyc+heredoc minus sfile).
Gate (count-only, run and committed before outcome code): per source, >=30 first-in-session timeouts in pyc+heredoc combined AND >=100 first-in-session sfile calls. A source failing the gate is VOID, not loosened.
Bars (per gated source): KEEP if (pyc+heredoc) timeout rate minus sfile rate >= 0.05 with CI lower > 0. DROP otherwise. Subagent is expected to be mostly deny rather than timeout; deny rate reported as secondary.
Secondary (descriptive, only if time): after a first pyc/heredoc timeout, the next 3 tool calls (all tools): sfile-run / write_file script / same shape again / other / none (stranded, own category).
Confound named up front: sfile calls often follow a write_file in the same session (agent already complied); the rate compare does not control for agent type or task.
