# r22 prereg (committed before scripts/r22_stale.py is run)
Hypothesis: clearing tool results older than K=20 calls (size >= S=2000 chars) removes >=25% of late-half tek Opus input-side carry (token-calls).
Frame/gate/ledger: identical to r6 (reread_compact.py: tek, claude-opus-5-5, T0 hard-coded, median split, compaction windows, 20% call-count gate, 1.96 chars/tok, late half read once; gui/comp recon/actual gate already passed in r6).
Metric: sum over tool results with size>=S of sz*max(reads-K,0) / total recon chars (all tools, all gated sessions), session bootstrap 95% CI.
Verdict: KEEP-as-proposal if CI lower >= 0.25; DROP if CI upper < 0.25; else INCONCLUSIVE. Sensitivity (descriptive, not verdict): K in {10,40}, S in {500,8000}; by source. Control: r6 all8k reproduced (late 0.193).
Caveats declared: upper bound (no stub cost, no re-fetch), goal 3 not measurable offline, not the harness.json split, K/S chosen before looking.
