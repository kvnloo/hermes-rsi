"""r87 POST HOC (not in verdict): command heads of the blocked opportunities at k=1..10, sibling-path matches."""
import collections
import json
import re
from pathlib import Path

src = Path("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r87_run.py").read_text()
src = src.replace('OUT.write_text(json.dumps(res, indent=1))\nprint(json.dumps(res, indent=1))', '')
exec(compile(src, "r87_run", "exec"))

heads_tally, sets = collections.Counter(), collections.Counter()
for key in sorted(sess):
    v = sorted(sess[key], key=lambda r: r["ts"])
    block = next((r for r in v if r["cls"] == "live_guard"), None)
    later = [r for r in v if block and r["opp"] and r["ts"] > block["ts"]]
    if len(later) < 3:
        continue
    for r in later[:10]:
        if r["cls"] == "live_guard":
            h = heads(r["cmd"])
            if h and h[0] == "cd" and len(h) > 1:
                h = h[1:]
            heads_tally[h[0][:20] if h else ""] += 1
            sets["+".join(sorted({x[:12] for x in h if x != "cd"}))[:80]] += 1

sib = re.compile(re.escape(LIVE) + r"(?![\w.-])")
opps = [r for r in rows if r["opp"]]
only_sib = [r for r in opps if not sib.search(r["cmd"] + "\n" + str(parsed(r).get("workdir") or ""))]
out = {"blocked_first_head_after_cd": heads_tally.most_common(), "n": sum(heads_tally.values()),
       "head_sets_top": sets.most_common(15), "opps": len(opps), "opps_only_sibling_path": len(only_sib),
       "opps_only_sibling_blocked": sum(r["cls"] == "live_guard" for r in only_sib)}
Path("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r87_post.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
