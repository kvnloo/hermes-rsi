"""POST HOC: what share of the r9/r13 tek/pc A/B units contain a patch/write_file call (the hook only logs changed-files turns)?"""
import sys, json, collections
sys.path.insert(0, "scripts")
from r6_common import load_units

U = [t for t in load_units(sys.argv[1]) if t["clean"] and not t["steer"] and t["prof"] in ("tek", "pc")]
E = [t for t in U if any(x in ("patch", "write_file") for x in t["tools"])]
out = dict(units=len(U), edit_units=len(E), share=round(len(E) / len(U), 3),
           by_prof={p: [sum(1 for t in U if t["prof"] == p), sum(1 for t in E if t["prof"] == p)] for p in ("tek", "pc")},
           sessions=len({(t["prof"], t["sid"]) for t in U}), edit_sessions=len({(t["prof"], t["sid"]) for t in E}))
from r6_common import ev
M = [t for t in U if t["next_real"] and not ev(t["tools"], "lookup")]
ME = [t for t in M if any(x in ("patch", "write_file") for x in t["tools"])]
out["evidence_missing_with_next"] = len(M)
out["evidence_missing_with_next_edit"] = len(ME)
json.dump(out, open("results/r16c_units_edit.json", "w"), indent=1)
print(json.dumps(out))
