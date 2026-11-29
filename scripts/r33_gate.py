# r33 count gate: denominators only, no arm scored.
import json, pickle, re, sys
from pathlib import Path
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
rows = pickle.load(open(W / "r5_calls.pkl", "rb")); sp = json.loads((W / "toolfail_split.json").read_text())
tr = [r for r in rows if r["cts"] <= sp["until"] and r["started"] < sp["cutoff"]]
te = [r for r in rows if r["cts"] <= sp["until"] and r["started"] >= sp["cutoff"]]
FR = re.compile(r"(?s)^(?!.*\b(ssh|scp|rsync)\b).*\bfind\s+(/|~|\$HOME|/Users/\w+|/Users/\w+/(workspace|\.hermes))(\s|/\s|$)|\bmdfind\b")
def cmd(r):
    try:
        d = json.loads(r["args"]); return str(d.get("command") or d.get("code") or "")
    except Exception: return r["args"]
S = lambda r: r["profile"] + "/" + r["sid"]
st = {S(r) for r in tr}; se = {S(r) for r in te}
tt = [r for r in te if r["cls"] == "tool_timeout"]
nf = [r for r in tt if not (r["tool"] == "terminal" and FR.search(cmd(r)))]
seen = set(); first = []
for r in sorted(te, key=lambda r: r["cts"]):
    if r["cls"] == "tool_timeout" and S(r) not in seen:
        seen.add(S(r)); first.append(r)
N = [r for r in first if not (r["tool"] == "terminal" and FR.search(cmd(r)))]
print(json.dumps(dict(train=len(tr), test=len(te), test_tool_timeout=len(tt), test_tt_nonFR=len(nf), test_first_in_session_tt=len(first), N_nonFR_first=len(N), test_sessions=len(se), train_sessions=len(st), overlap=len(st & se))))
