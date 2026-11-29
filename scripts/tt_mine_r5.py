"""R5 step 2: TRAIN-ONLY mining of candidate tool_timeout rules (test rows never read here).
Prints for each candidate regex: train matches, train tool_timeout hits, precision, hours of hits."""
import json, pickle, re
from pathlib import Path
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
rows = pickle.load(open(W / "r5_calls.pkl", "rb"))
sp = json.loads((W / "toolfail_split.json").read_text())
tr = [r for r in rows if r["started"] < sp["cutoff"] and r["cts"] <= sp["until"] and r["tool"] == "terminal"]


def cmd(r):
    try:
        return str(json.loads(r["args"]).get("command") or "")
    except Exception:
        return r["args"]


NOSSH = r"(?s)^(?!.*\b(ssh|scp|rsync)\b)"
C = {
    "scan_any": NOSSH + r".*\b(find|mdfind|du|ls -R\w*|grep -[a-zA-Z]*r[a-zA-Z]*|rg)\b",
    "find_root": NOSSH + r".*\bfind\s+(/|~|\$HOME|/Users/\w+|/Users/\w+/(workspace|\.hermes))(\s|/\s|$)",
    "find_nodepth": NOSSH + r".*\bfind\s+\S+(?!.*-maxdepth)",
    "mdfind": r"\bmdfind\b",
    "du_any": NOSSH + r".*\bdu\b",
    "grep_r_home": NOSSH + r".*\bgrep\s+-[a-zA-Z]*r[a-zA-Z]*\s+.*(~|/Users/\w+|\$HOME)(\s|/\s|/\S*\s|$)",
    "ssh": r"\b(ssh|scp|rsync)\b",
    "sleep_long": r"\bsleep\s+\d{2,}",
    "python_script": r"\.venv/bin/python|python3? -I \S+\.py|\bpytest\b",
    "has_timeout_cmd": r"(^|[;&|\s])timeout \d+",
}
base = sum(r["cls"] == "tool_timeout" for r in tr) / len(tr)
print("train terminal calls", len(tr), "tt base rate", round(base, 4))
for k, rx in C.items():
    m = [r for r in tr if re.search(rx, cmd(r))]
    h = [r for r in m if r["cls"] == "tool_timeout"]
    print(f"{k:16s} n={len(m):6d} hits={len(h):4d} prec={len(h)/max(1,len(m)):.3f} lift={len(h)/max(1,len(m))/base:5.1f} hours={sum(r['gap'] for r in h)/3600:.1f}")
