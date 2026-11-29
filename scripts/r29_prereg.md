# r29 prereg (written before the run)
Hypothesis: a kevin_header block is cheap. Per block, gap = ts(next terminal/execute_code call in same session) - ts(block).
Rows: work/failures/r28_rows.jsonl.gz (terminal/execute_code only, so the gap is an upper-bound proxy: other tools may sit between).
Bar: median gap <= 60 s AND sum of gaps <= 1800 s over blocks <= 3 h. Else the class is not zero-hour.
Advisor rate-limited this round (not consulted); noted in ledger.
