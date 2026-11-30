exec(open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r82_lib.py").read())
import statistics as st
CAPS = 3600.0
ev = []
dropped = 0
for key, idxs in sess.items():
    for j, i in enumerate(idxs):
        r = rows[i]
        if r["tool"] != "terminal" or r["cls"] != "tool_timeout":
            continue
        if j + 1 >= len(idxs):
            dropped += 1
            continue
        L = rows[idxs[j + 1]]["ts"] - r["ts"]
        ev.append(dict(p=r["profile"], s=key, L=min(max(L, 0.0), CAPS), capped=L > CAPS))
T = [r["ts"] for r in rows]
days = (max(T) - min(T)) / 86400
print("events", len(ev), "dropped", dropped, "window days", round(days, 3))


def need(E, d):
    L = [e["L"] for e in E]
    m = st.mean(L)
    v = st.pvariance(L)
    n = 2 * (1.96 + 0.84) ** 2 * v / (0.3 * m) ** 2
    return m, st.median(L), v ** 0.5, n, 2 * n / (len(E) / d)


out = dict(events=len(ev), dropped=dropped, window_days=days, capped_share=sum(e["capped"] for e in ev) / len(ev))
m, md, sd, n, dn = need(ev, days)
out.update(mean=m, median=md, sd=sd, n_per_arm=n, days_needed=dn, per_day=len(ev) / days)
rng = np.random.default_rng(1)
sk = sorted({e["s"] for e in ev})
by = collections.defaultdict(list)
for e in ev:
    by[e["s"]].append(e)
bs = []
for _ in range(500):
    E = [x for k in rng.integers(0, len(sk), len(sk)) for x in by[sk[k]]]
    if len(E) > 2:
        bs.append(need(E, days)[4])
out["days_ci"] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
for p in ("tek", "poteto", "pc"):
    E = [e for e in ev if e["p"] == p]
    out[p] = dict(n=len(E), per_day=len(E) / days, **(dict(zip(("mean", "median", "sd", "n_per_arm", "days_needed"), need(E, days))) if len(E) > 2 else {}))
out["verdict"] = "KEEP" if dn <= 28 else ("DROP" if dn >= 90 else "INCONCLUSIVE")
json.dump(out, open(RES / "r82_out.json", "w"), indent=1)
print(json.dumps(out, indent=1))
