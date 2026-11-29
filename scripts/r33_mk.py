"""Builds r33_retry.py from r16_retry.py (patch/execute_code failure streaks)."""
import os
d = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(d, "r16_retry.py")).read()
s = s.replace("Round 16: blind-retry streak ledger.", "Round 33: patch/execute_code retry streaks (r16 copy).")
s = s.replace("results/r16_%s%s.json", "results/r33_%s%s.json")
s = s.replace('out.append(a.get("command", "") if isinstance(a, dict) else "")',
              'out.append(" ".join(str(v) for v in a.values()) if isinstance(a, dict) else "")')
s = s.replace('''def failed(cmd, res):
    try:
        j = json.loads(res)
''', '''def failed(cmd, res, tool=None):
    try:
        j = json.loads(res)
        if tool == "patch":
            return isinstance(j, dict) and ("error" in j or j.get("success") is False)
        if tool == "execute_code":
            return isinstance(j, dict) and j.get("status") == "error"
''')
s = s.replace('''            if tool == "terminal":
                NF['term'] += 1
                if failed(cmd, res or ""):''', '''            if tool in ("patch", "execute_code"):
                NF[tool] += 1
                if failed(cmd, res or "", tool):''')
s = s.replace('elif tool in ("write_file", "patch", "execute_code"):', 'elif tool == "write_file":')
assert s.count("tool in (\"patch\", \"execute_code\")") == 1 and "r33_%s" in s and "elif tool == \"write_file\"" in s
open(os.path.join(d, "r33_retry.py"), "w").write(s)
