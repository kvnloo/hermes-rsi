# r42 prereg (written before any per-session lookup)
Hypothesis: the 2 observer N211 rules (M1: sessions 8074a2, 58753f; M2: a2c75f, 98480b, de8e64; run 20261127-1925 findings.md) rest on real owner messages.
Data: runs/20261127-1925/context/months-corrections.tsv (333 rows), r41 classifier unchanged (INJ regex, normalised-text dedupe, first occurrence kept as clean).
Cited msg ids: M1 76791,76797,129288; M2 21409,70118,73664,73689,73698 (8 total, from findings.md).
Metric: cited ids present in TSV AND classified clean-distinct (k/8), plus clean-distinct rows per cited session. 6-hex prefix must match exactly one session.
Bar PASS: 8/8 cited ids clean-distinct and 5/5 sessions resolve uniquely. Else FAIL (report which). Wilson CI on k/8 reported; expected wide.
Scope: evidential support for the quotes, not rule correctness. Not frozen split, no labels, no retrain. Dups counted once (first occurrence by TSV order).
