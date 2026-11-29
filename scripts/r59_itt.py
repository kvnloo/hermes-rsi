import json, random, re, sqlite3
d = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi/data.db?mode=ro&immutable=1", uri=True)
dec = d.execute("select session_id, arm from decisions where platform='kanban'").fetchall()
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/state.db?mode=ro", uri=True)
tmax = c.execute("select max(last_activity_at) from sessions").fetchone()[0] or 0
sess = {}
for sid, st in c.execute("select id, started_at from sessions where source='kanban'").fetchall():
    m = c.execute("select role, content, timestamp from messages where session_id=? and active=1 order by id", (sid,)).fetchall()
    if not m or m[0][0] != "user":
        continue
    t = re.match(r"# Kanban task (t_\w+)", m[0][1] or "")
    if t:
        sess[sid] = dict(tid=t.group(1), start=st, end=m[-1][2])
by = {}
for s, r in sess.items():
    by.setdefault(r["tid"], []).append(r)
f = dict(decisions=len(dec), no_session=0, recurring=0, last24h=0)
units = []
for sid, arm in dec:
    r = sess.get(sid)
    if not r:
        f["no_session"] += 1
        continue
    g = by[r["tid"]]
    if len(g) > 10:
        f["recurring"] += 1
        continue
    if r["end"] > tmax - 86400:
        f["last24h"] += 1
        continue
    units.append(dict(t=r["tid"], arm=arm, re=int(any(o["start"] > r["end"] for o in g if o is not r))))


def rd(us):
    a = [u["re"] for u in us if u["arm"] == "treat"]
    b = [u["re"] for u in us if u["arm"] == "control"]
    return sum(a) / len(a) - sum(b) / len(b) if a and b else None


random.seed(0)
ts = sorted({u["t"] for u in units})
bk = {}
for u in units:
    bk.setdefault(u["t"], []).append(u)
bs = sorted(x for x in (rd([u for t in (random.choice(ts) for _ in ts) for u in bk[t]]) for _ in range(1000)) if x is not None)
out = dict(funnel=f, units=len(units), tasks=len(ts))
for arm in ("treat", "control"):
    us = [u for u in units if u["arm"] == arm]
    out[arm] = dict(n=len(us), events=sum(u["re"] for u in us), rate=round(sum(u["re"] for u in us) / max(1, len(us)), 3))
out["events_total"] = out["treat"]["events"] + out["control"]["events"]
out["rd_treat_minus_control"] = rd(units)
out["ci95"] = [bs[int(.025 * len(bs))], bs[int(.975 * len(bs))]] if bs else None
print(json.dumps(out, indent=1))
