exec(open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r82_lib.py").read())
import statistics as st
# post hoc (after r82_run numbers): downstream endpoint D = seconds lost to further terminal tool_timeouts in next 10 same-session rows
ev = []
tie = 0
for key, idxs in sess.items():
    for j, i in enumerate(idxs):
        r = rows[i]
        if r["tool"] != "terminal" or r["cls"] != "tool_timeout":
            continue
        nxt = idxs[j + 1: j + 11]
        if nxt and rows[nxt[0]]["ts"] == r["ts"]:
            tie += 1
        D = 0.0
        for k in nxt:
            b = rows[k]
            if b["tool"] == "terminal" and b["cls"] == "tool_timeout":
                kk = idxs.index(k)
                D += (rows[idxs[kk + 1]]["ts"] - b["ts"]) if kk + 1 < len(idxs) else 0.0
        ev.append(dict(p=r["profile"], D=min(D, 3600.0), key=bool(r["tok"] & KEYS)))
print("events", len(ev), "same-ts next row", tie, "already has key", sum(e["key"] for e in ev))
T = [r["ts"] for r in rows]
days = (max(T) - min(T)) / 86400
D = [e["D"] for e in ev]
m, v = st.mean(D), st.pvariance(D)
out = dict(events=len(ev), tie=tie, has_key=sum(e["key"] for e in ev), share_D_pos=sum(d > 0 for d in D) / len(D), mean=m, sd=v ** .5)
if m > 0:
    n = 2 * 7.84 * v / (0.3 * m) ** 2
    out.update(n_per_arm=n, days=2 * n / (len(ev) / days))
    E2 = [e["D"] for e in ev if not e["key"]]
    m2, v2 = st.mean(E2), st.pvariance(E2)
    n2 = 2 * 7.84 * v2 / (0.3 * m2) ** 2
    out.update(nudgeable=len(E2), days_nudgeable=2 * n2 / (len(E2) / days))
    pp = collections.Counter(e["p"] for e in ev if True)
    out["poteto_events_per_day"] = pp["poteto"] / days
    out["poteto_days"] = 2 * n / (pp["poteto"] / days)
print(json.dumps(out, indent=1))
json.dump(out, open(RES / "r82_post.json", "w"), indent=1)
