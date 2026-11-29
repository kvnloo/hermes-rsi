# r20 results (prereg results/r20_prereg.md)

units 49; newest state.db ts 1795939596

- control: n 32, readable 32 (1.000, CI (np.float64(0.891), 1.0)), no edited path 0, censored 0; re-edit among readable 0/32 (0.000, CI (0.0, np.float64(0.109)))
- treat: n 17, readable 17 (1.000, CI (np.float64(0.805), 1.0)), no edited path 0, censored 0; re-edit among readable 9/17 (0.529, CI (np.float64(0.278), np.float64(0.77)))

Bar: readable >= 0.90 in each arm -> PASS

Post hoc check (after bar result): control units with ANY assistant message in the 24h after the stop: 0/32; treat 17/17 (user msg after: control 0/32, treat 5/17). So control re-edit 0/32 is structural (session has no continuation after the stop), not an observed outcome; treat 9/17 includes the nudge-induced continuation. Literal bar PASS, but the outcome is vacuous as a both-arm measure.
