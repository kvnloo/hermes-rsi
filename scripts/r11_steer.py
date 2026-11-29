"""r11: parent-side intervention (steer/stop) vs dispatched children in gui parents; parent-level power."""
import sqlite3, json

c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
par = {}
for sid, st in c.execute("select id,started_at from sessions where source='gui'"):
    par[sid] = dict(st=st, disp=0, steer=0, stop=0, kids=0)
q = ("select m.session_id,m.content from messages m join sessions s on s.id=m.session_id "
     "where s.source='gui' and m.tool_name='delegate_task' and m.role='tool'")
for sid, content in c.execute(q):
    try:
        j = json.loads(content)
    except Exception:
        continue
    p = par[sid]
    if j.get("status") == "dispatched":
        p["disp"] += 1
    if j.get("action") == "steer":
        p["steer"] += 1
    if j.get("action") == "stop":
        p["stop"] += 1
for (sid,) in c.execute("select parent_session_id from sessions where source='subagent'"):
    if sid in par:
        par[sid]["kids"] += 1
ps = [v for v in par.values() if v["kids"] > 0]
n = len(ps)
inter = [1 if v["steer"] + v["stop"] > 0 else 0 for v in ps]
kids = sum(v["kids"] for v in ps)
print("gui parents with children", n, "children", kids, "dispatch calls", sum(v["disp"] for v in ps))
print("steer", sum(v["steer"] for v in ps), "stop", sum(v["stop"] for v in ps),
      "per child %.3f" % (sum(v["steer"] + v["stop"] for v in ps) / kids))
p = sum(inter) / n
print("parents with >=1 intervention: %d/%d = %.3f" % (sum(inter), n, p))
span = (max(v["st"] for v in ps) - min(v["st"] for v in ps)) / 86400
print("parents/day %.2f span %.1f d" % (n / span, span))
za, zb = 1.645, 0.842
for lab, p1 in (("x2 relative", min(0.99, 2 * p)), ("x1.5 relative", min(0.99, 1.5 * p)), ("+0.10 abs", p + 0.10)):
    nn = (za + zb) ** 2 * (p * (1 - p) + p1 * (1 - p1)) / (p1 - p) ** 2
    print("detect %s (%.2f vs %.2f): per-arm parents %.0f -> days at 50/50 %.0f" % (lab, p1, p, nn, nn / (n / span / 2)))
