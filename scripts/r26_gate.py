"""r26 gate: counts only. r23 out-of-time rows (sessions after snapshot `until`), terminal calls matching r5 find_root regex.
Prints count vs bar -> PASS/FAIL, nothing else."""
import gzip, json, re
W = "/Volumes/sandbox/tek/rsi-lab/work/failures/"
FR = r"(?s)^(?!.*\b(ssh|scp|rsync)\b).*\bfind\s+(/|~|\$HOME|/Users/\w+|/Users/\w+/(workspace|\.hermes))(\s|/\s|$)"
fires = tt = 0
for l in gzip.open(W + "r23_rows.jsonl.gz", "rt"):
    r = json.loads(l)
    if r["tool"] != "terminal":
        continue
    try:
        c = str(json.loads(r["args"]).get("command") or "")
    except Exception:
        c = r["args"]
    if re.search(FR, c):
        fires += 1
    tt += r["cls"] == "tool_timeout"
print("find_root fires", fires, "bar 60 ->", "PASS" if fires >= 60 else "FAIL")
print("tool_timeout positives", tt, "bar 40 ->", "PASS" if tt >= 40 else "FAIL")
