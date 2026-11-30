# r89 classification rule (committed before the table is filled)

Round type: null model round (audit). No model, no harness.json scoring, no old row edited, no old verdict changed.
Disclosure: rows 1-9, 68-76, 79-82 of the repaired ledger and the advisor's suggested pairs were read before this
rule was written. One rater, not blind.

Scope: ledger rows 68-87 and notes/r68.md..r87.md (where present), compared with own rows 1-63 (repaired ledger;
60-63 are reconstructed and weaker) and, for citations, with failures rows 1-63.

Primary class per row, first that applies:
1. FALSE_PREMISE: row or note states a fact about earlier work (e.g. "untried", "not done") or about a wake
   condition that an own row 1-63 contradicts. Quote both.
2. FOREIGN_CITE: cites rN (N<=63, no track named) whose content matches failures row N and not own row N.
3. DUPLICATE: same predictor or measure, same target and same population as an own row 1-63, and that row is not cited.
4. UNCITED_PRIOR: an own row 1-63 on the same target or the same measure bears on the row and is not cited, but the
   question differs.
5. UNCHANGED: none of the above found (not proof none exists).

Metric: number of rows 68-87 in each class.
