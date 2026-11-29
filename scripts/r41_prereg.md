# r41 prereg (before running), date -u 2026-11-29
Hypothesis: observer N211 input (runs/20261127-1925/context/months-corrections.tsv, 333 rows) is mostly genuine
distinct owner corrections. Metric: share of rows that are distinct (by normalised text) AND not a system injection
(text starts with "[Your active task list", "[CONTEXT", "[SYSTEM", "[Note:" or similar bracketed harness block).
Bar: >=0.50 clean-distinct share = the 5 rules rest on usable input; <0.50 = input contaminated, rules unreliable.
Secondary (descriptive, no bar): r11-style base surrogate (next-text TF-IDF LR, trained on all labels.json) flagged
rate on clean rows vs the Nov labelled base rate. CI: Wilson for share. Read-only; no labels; not frozen split.
