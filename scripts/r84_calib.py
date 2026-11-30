"""r84 calibration: on KNOWN exit_code==124 rows only, where does the timeout marker sit?
Usage: r84_calib.py CUT_EPOCH. Reads state.db read-only. Counts no class-None candidate."""
import collections
import json
import re
import sqlite3
import sys

CUT = float(sys.argv[1])
MARK = re.compile(r"\[Command timed out after \d+(\.\d+)?s\]")
n = collections.Counter()
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    q = "select content, tool_name from messages where role='tool' and active=1 and timestamp<? and content like '%124%'"
    for content, tn in c.execute(q, (CUT,)):
        try:
            d = json.loads(content)
        except Exception:
            continue
        if not isinstance(d, dict) or d.get("exit_code") != 124:
            continue
        out = str(d.get("output") or "")
        n["pos_124"] += 1
        n["err_empty"] += not d.get("error")
        m = list(MARK.finditer(out))
        n["marker_in_output"] += bool(m)
        n["marker_at_tail"] += bool(m) and m[-1].end() == len(out.rstrip())
        n["marker_anywhere_content"] += bool(MARK.search(content))
        n["loose_phrase_in_output"] += "timed out after" in out
        n["keys:" + ",".join(sorted(d))] += 1
        n[f"tool:{tn}"] += 1
        if not m and n["shown"] < 6:
            n["shown"] += 1
            print("NOMARK tail:", repr(out[-200:]), "err:", repr(str(d.get("error"))[:80]))
for k, v in sorted(n.items()):
    print(v, k)
