# r74 prereg (written before any per-tool precision number is opened)
The r73 fresh window was already scored once (recall 0.635, false-nudge share 0.644 over all calls). This round only splits the fires by tool.
H: tool-gating the frozen r61 cut (0.33588) cuts fires >=25% while losing <=0.05 first-position recall.
Rule, chosen on the r60 window only: suppress fires on any tool with >=20 r60 fires, r60 fire precision (fire and cls not None) < 0.15, and <5% of r60 first-pos.
Eval on r73 fresh rows with the frozen rule: relative fire reduction, recall change, precision before/after.
Bars: reduction >=0.25 AND recall loss <=0.05 -> KEEP. Otherwise DROP. Descriptive only; no model change.
