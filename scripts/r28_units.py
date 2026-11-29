"""r23 step 1: tek edit-turn units with edited paths, evidence flag, later same-session turns. Marginals only.
usage: python -I r23_units.py <out.json>   (run with -I; r6_common imported by path insert below)
Unit = tek interactive turn (human msg to next human msg; injected asks are not human) that ends clean and whose
tool calls include patch/write_file. ev = r6_common.ev(tools,'run'). later_paths = paths edited by later turns in the
same session that end within 24h of the unit end. Prints NO outcome-by-arm numbers."""
import json, sqlite3, sys, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r6_common import ev, injected, MUT

SRC = ("gui", "tui", "api_server", "local", "acp", "desktop")
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro&immutable=1", uri=True)
tmax = c.execute("select max(timestamp) from messages").fetchone()[0]


def paths_of(tcs):
    out = []
    try:
        for x in json.loads(tcs):
            f = x["function"]
            if f["name"] in MUT:
                p = json.loads(f.get("arguments") or "{}").get("path")
                if p:
                    out.append(p)
    except Exception:
        pass
    return out


units = []
q = "select id, source from sessions where source in (%s)" % ",".join("?" * len(SRC))
for sid, src in c.execute(q, SRC).fetchall():
    ms = c.execute("select role, content, tool_calls, display_kind, timestamp from messages where session_id=? and active=1 order by id", (sid,)).fetchall()
    hum = [i for i, m in enumerate(ms) if m[0] == "user" and not (m[3] or "") and not injected(m[1])]
    turns = []
    for k, i in enumerate(hum):
        j = hum[k + 1] if k + 1 < len(hum) else len(ms)
        seg = ms[i + 1:j]
        tools, ps = [], []
        for r, ct, tcs, dk, ts in seg:
            if r == "assistant" and tcs:
                try:
                    tools += [x["function"]["name"] for x in json.loads(tcs)]
                except Exception:
                    pass
                ps += paths_of(tcs)
        last = seg[-1] if seg else None
        clean = bool(last and last[0] == "assistant" and not last[2] and (last[1] or "").strip())
        turns.append(dict(tools=tools, paths=ps, clean=clean, end=last[4] if last else ms[i][4], has_next=k + 1 < len(hum)))
    for a, t in enumerate(turns):
        if not t["paths"] or not t["clean"]:
            continue
        later = [u for u in turns[a + 1:] if u["end"] <= t["end"] + 86400]
        lp = sorted({p for u in later for p in u["paths"]})
        units.append(dict(tools=t["tools"], sid=sid, src=src, idx=a, end=t["end"], paths=sorted(set(t["paths"])), ev=bool(ev(t["tools"], "run")),
                          n_later_turns=len(later), later_paths=lp, cens=t["end"] + 86400 > tmax, has_next=t["has_next"]))
json.dump(dict(tmax=tmax, units=units), open(sys.argv[1], "w"))
U = units
print("units", len(U), "sessions", len({u["sid"] for u in U}), "by src", dict(collections.Counter(u["src"] for u in U)))
print("censored(24h)", sum(u["cens"] for u in U), "has_next_human", sum(u["has_next"] for u in U), "with later turn <=24h", sum(u["n_later_turns"] > 0 for u in U))
print("evidence_present share", round(sum(u["ev"] for u in U) / len(U), 3), "missing n", sum(not u["ev"] for u in U), "present n", sum(u["ev"] for u in U))
hp = collections.Counter(p for u in U for p in u["paths"])
print("top paths", hp.most_common(8))
top5 = dict(hp.most_common(5))
print("units whose every path in top-5 hot", sum(all(p in top5 for p in u["paths"]) for u in U))
