"""r11 follow-up: map parent steer calls to child sessions (sa-id lives in child model_config), child-level steered rate,
parent-clustered bootstrap, and days-to-power for a per-child randomized pin (rule out x1.5 and x2 of the Opus rate)."""
import sqlite3, json, re, random, collections

c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
kids = {}
sa2 = {}
for sid, par, mc, model, st in c.execute(
        "select s.id,s.parent_session_id,s.model_config,s.model,s.started_at from sessions s "
        "join sessions p on p.id=s.parent_session_id where s.source='subagent' and p.source='gui'"):
    fam = "opus" if "opus" in (model or "") else "sonnet" if "sonnet" in (model or "") else "other"
    kids[sid] = dict(par=par, fam=fam, st=st, steered=0, stopped=0)
    for x in set(re.findall(r"sa-\d+-[0-9a-f]{6,}", mc or "")):
        sa2[(par, x)] = sid
q = ("select m.session_id,m.tool_calls from messages m join sessions s on s.id=m.session_id "
     "where s.source='gui' and m.role='assistant' and m.tool_calls like '%delegate_task%'")
for sid, tc in c.execute(q):
    try:
        calls = json.loads(tc)
    except Exception:
        continue
    for k in calls:
        try:
            a = json.loads(k["function"]["arguments"])
        except Exception:
            continue
        ch = sa2.get((sid, a.get("subagent_id")))
        if ch and a.get("action") == "steer":
            kids[ch]["steered"] = 1
        if ch and a.get("action") == "stop":
            kids[ch]["stopped"] = 1
span = (max(k["st"] for k in kids.values()) - min(k["st"] for k in kids.values())) / 86400
op = [k for k in kids.values() if k["fam"] == "opus"]
so = [k for k in kids.values() if k["fam"] == "sonnet"]
for lab, s in (("opus", op), ("sonnet", so)):
    print(lab, "children", len(s), "parents", len({k["par"] for k in s}),
          "steered %.3f" % (sum(k["steered"] for k in s) / len(s)), "stopped %.3f" % (sum(k["stopped"] for k in s) / len(s)))
print("gui children/day %.1f over %.1f d" % (len(op) / span, span))
# parent-clustered bootstrap CI for opus steered rate and design effect
random.seed(1)
bp = collections.defaultdict(list)
for k in op:
    bp[k["par"]].append(k["steered"])
ps = list(bp)
rates = []
for _ in range(2000):
    s = [x for p in random.choices(ps, k=len(ps)) for x in bp[p]]
    rates.append(sum(s) / len(s))
rates.sort()
p = sum(k["steered"] for k in op) / len(op)
v_cl = sum((r - p) ** 2 for r in rates) / len(rates)
deff = v_cl / (p * (1 - p) / len(op))
print("opus steered %.3f boot CI %.3f-%.3f deff %.2f" % (p, rates[50], rates[1949], deff))
za, zb = 1.645, 0.842
for lab, m in (("x1.5", 1.5), ("x2", 2.0)):
    p1 = min(0.99, p * m)
    n = (za + zb) ** 2 * (p * (1 - p) + p1 * (1 - p1)) / (p1 - p) ** 2 * deff
    print("rule out %s (%.2f vs %.2f): per-arm children (clustered) %.0f, days at 50/50 %.1f" % (lab, p1, p, n, n / (len(op) / span / 2)))
