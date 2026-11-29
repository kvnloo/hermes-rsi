"""r11: parent-side outcome base rate for subagents; days-to-power for a Sonnet/Opus pin A/B.
Outcome redel: same parent spawns a later child within W s of this child's end whose first user
message shares >=J token-Jaccard with this child's. Outcome owner: parent's next user message within W s.
"""
import sqlite3, re, json, sys, collections, statistics

DB = "file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro"
W = float(sys.argv[1]) if len(sys.argv) > 1 else 1800.0
J = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
T0 = 1763769600  # 2026-11-22 00:00Z
OUT = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r11_kids.json"
c = sqlite3.connect(DB, uri=True)
rows = c.execute(
    "select c.id,c.parent_session_id,c.model,c.started_at,coalesce(c.ended_at,c.last_activity_at),"
    "c.estimated_cost_usd,c.api_call_count,p.source from sessions c join sessions p on p.id=c.parent_session_id "
    "where c.source='subagent' and c.started_at>=?", (T0,)).fetchall()


def tok(s):
    return set(re.findall(r"[a-z0-9_/.\-]{3,}", (s or "").lower()))


def first_goal(sid):
    r = c.execute("select content from messages where session_id=? and role='user' order by id limit 1", (sid,)).fetchone()
    return tok((r[0] if r else "")[:3000])


def jac(a, b):
    return len(a & b) / max(1, len(a | b))


kids = []
for sid, par, model, st, en, cost, calls, psrc in rows:
    kids.append(dict(id=sid, par=par, model=model or "", st=st, en=en or st, cost=cost or 0,
                     calls=calls or 0, psrc=psrc, g=first_goal(sid)))
bypar = collections.defaultdict(list)
for k in kids:
    bypar[k["par"]].append(k)
umsg = {}
for par in bypar:
    umsg[par] = [r[0] for r in c.execute(
        "select timestamp from messages where session_id=? and role='user' and active=1 order by timestamp", (par,))]
for k in kids:
    sib = [s for s in bypar[k["par"]] if s is not k and 0 < s["st"] - k["en"] <= W]
    k["redel"] = int(any(jac(k["g"], s["g"]) >= J for s in sib))
    k["sibling"] = int(len(sib) > 0)
    k["owner"] = int(any(k["en"] < t <= k["en"] + W for t in umsg[k["par"]]))
json.dump([{x: y for x, y in k.items() if x != "g"} for k in kids], open(OUT, "w"))


def fam(m):
    m = m.lower()
    return "opus" if "opus" in m else "sonnet" if "sonnet" in m else "other"


print("W", W, "J", J, "kids", len(kids))
for ps in ("gui", "cron", "kanban"):
    for f in ("opus", "sonnet"):
        s = [k for k in kids if k["psrc"] == ps and fam(k["model"]) == f]
        if not s:
            continue
        n = len(s)
        print(ps, f, "n", n, "parents", len({k["par"] for k in s}),
              "redel %.3f" % (sum(k["redel"] for k in s) / n),
              "sibling %.3f" % (sum(k["sibling"] for k in s) / n),
              "owner %.3f" % (sum(k["owner"] for k in s) / n),
              "cost/child %.2f" % (sum(k["cost"] for k in s) / n))
g = [k for k in kids if k["psrc"] == "gui" and fam(k["model"]) == "opus"]
days = (max(k["st"] for k in g) - min(k["st"] for k in g)) / 86400
print("gui opus children/day %.1f parents/day %.1f days %.2f" % (len(g) / days, len({k["par"] for k in g}) / days, days))
for key in ("redel", "owner"):
    p = sum(k[key] for k in g) / len(g)
    grp = collections.defaultdict(list)
    for k in g:
        grp[k["par"]].append(k[key])
    m = len(grp)
    N = len(g)
    ssb = sum(len(v) * (statistics.mean(v) - p) ** 2 for v in grp.values())
    ssw = sum(sum((x - statistics.mean(v)) ** 2 for x in v) for v in grp.values())
    msb = ssb / (m - 1)
    msw = ssw / (N - m)
    n0 = (N - sum(len(v) ** 2 for v in grp.values()) / N) / (m - 1)
    icc = max(0, (msb - msw) / (msb + (n0 - 1) * msw))
    deff = 1 + (N / m - 1) * icc
    print(key, "p=%.3f ICC=%.3f mean cluster %.1f deff %.2f" % (p, icc, N / m, deff))
    for mde in (0.05, 0.10):
        n = (1.645 + 0.842) ** 2 * 2 * p * (1 - p) / mde ** 2
        per_day = len(g) / days / 2
        print("  margin %.2f: per-arm %.0f, clustered %.0f, days at 50/50 %.1f" % (mde, n, n * deff, n * deff / per_day))
