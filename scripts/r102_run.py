"""r102: census of held refusals (see r102_prereg.md). Usage: python -I -B r102_run.py sidecar_dir out.json"""
import collections
import json
import re
import sqlite3
import sys

sys.path.insert(0, sys.argv[1])
from rsi_sidecar import toolfail as T  # noqa: E402

MARK = "HELD for Kevin as H-"
LO, HI = 1796032800, 1796033280  # 2026-11-30 10:00:00Z .. 10:08:00Z


def anchored(content):
    try:
        d = json.loads(content)
    except Exception:
        d = None
    text = str(d.get("error") or "") if isinstance(d, dict) else content.lstrip()
    return text.startswith(MARK)


def census():
    hits, other = [], collections.Counter()
    for p in ("tek", "poteto", "pc"):
        c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro" % p, uri=True)
        q = ("select m.session_id, s.source, m.tool_name, m.content, m.active from messages m "
             "join sessions s on s.id=m.session_id where m.role='tool' and m.timestamp>=? and m.timestamp<? "
             "and instr(m.content,?)>0")
        for sid, source, tool, content, active in c.execute(q, (LO, HI, MARK)):
            if anchored(content):
                hits.append((p, sid, source, tool, content, active))
            else:
                other[p] += 1
    return hits, other


def classes(hits):
    return dict(collections.Counter(str(T.classify(h[4])) for h in hits))


hits, other = census()
base = classes(hits)
T.CLASS_RE.insert(0, ("held", re.compile(r"^HELD for Kevin as H-")))
variant = classes(hits)
n, sessions = len(hits), len({(h[0], h[1]) for h in hits})
none_share = base.get("None", 0) / n if n else None
if n < 10 or sessions < 3:
    verdict = "INCONCLUSIVE"
else:
    verdict = "KEEP" if none_share >= 0.8 else "DROP" if none_share < 0.5 else "INCONCLUSIVE"
out = {"window": [LO, HI], "n": n, "sessions": sessions,
       "by_profile": dict(collections.Counter(h[0] for h in hits)),
       "by_source": dict(collections.Counter(h[2] for h in hits)),
       "by_tool": dict(collections.Counter(str(h[3]) for h in hits)),
       "inactive_rows": sum(not h[5] for h in hits),
       "classify_baseline": base, "none_share": none_share, "classify_variant": variant,
       "unanchored_rows_by_profile": dict(other), "verdict": verdict}
print(json.dumps(out, indent=1))
with open(sys.argv[2], "w") as f:
    json.dump(out, f, indent=1)
