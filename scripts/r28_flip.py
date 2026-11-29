"""r28: proxy(run) vs shipped evidence_present, per kind. usage: python -I r28_flip.py units.json out.json"""
import json, sys
MUT = {"patch", "write_file"}
ET = {"run": {"terminal", "execute_code", "process_manage"}, "visual": {"vision_analyze", "computer_use"},
      "lookup": {"read_file", "search_files", "session_search", "web_search", "web_extract", "terminal"}}


def shipped(tools, kind):  # same logic as __init__.py:139
    le = max((i for i, t in enumerate(tools) if t in MUT), default=-1)
    w = ET[kind]
    return any(t in w or (kind == "visual" and t.startswith("browser")) for t in tools[le + 1:])


U = json.load(open(sys.argv[1]))["units"]
out = {"n": len(U)}
for k in ET:
    fl = sum(shipped(u["tools"], "run") != shipped(u["tools"], k) for u in U)
    out[k] = dict(missing=sum(not shipped(u["tools"], k) for u in U), flips=fl, flip_share=round(fl / len(U), 3),
                  run_missing_but_kind_present=sum((not shipped(u["tools"], "run")) and shipped(u["tools"], k) for u in U))
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(json.dumps(out, indent=1))
