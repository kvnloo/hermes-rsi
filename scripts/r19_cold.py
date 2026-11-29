"""Round 19: does job identity explain cron cold-start cache-write? See notes/r19_prereg.md"""
import sqlite3, numpy as np, collections
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
S = db.execute("select id,started_at,cache_write_tokens,cache_read_tokens,api_call_count,title,tool_names,system_prompt_hash,"
               "length(coalesce(system_prompt,'')) from sessions where source='cron' and model='claude-opus-5-5' "
               "and started_at>=1795336911.9 and started_at<=1795953351.5 and api_call_count>0").fetchall()
med = np.median([s[1] for s in S])
L = [s for s in S if s[1] >= med]
tot_cw = sum(s[2] for s in L)
R = []
for sid, st, cw, cr, n, t, tn, h, spl in L:
    ms = db.execute("select role,coalesce(length(content),0)+coalesce(length(tool_calls),0),timestamp from messages "
                    "where session_id=? order by timestamp,id", (sid,)).fetchall()
    first = True; app = 0.0; lastA = None; gap = False
    for role, ln, ts in ms:
        x = ln / 3.5
        if role == "assistant":
            if lastA is not None and ts - lastA > 300:
                gap = True
            lastA = ts
            if first:
                first = False
            else:
                app += x
        elif not first:
            app += x
    R.append(dict(job=(t or "(untitled)").split(" · ")[0], tn=tn, h=h, cw=cw, cr=cr, n=n, cold=cw - app, gap=gap))
print("late", len(L), "no-gap", sum(not r["gap"] for r in R), "total cw", tot_cw)
NG = [r for r in R if not r["gap"]]


def eta(rows, key, minn=5, perm=2000, seed=0):
    g = collections.defaultdict(list)
    for r in rows:
        g[r[key]].append(r["cold"])
    g = {k: v for k, v in g.items() if len(v) >= minn}
    x = np.array([c for v in g.values() for c in v])
    lab = np.array([k for k, v in g.items() for _ in v], dtype=object)

    def e(lbl):
        m = x.mean()
        ss = sum(len(x[lbl == k]) * (x[lbl == k].mean() - m) ** 2 for k in g)
        return ss / ((x - m) ** 2).sum()
    obs = e(lab)
    rng = np.random.default_rng(seed)
    null = [e(rng.permutation(lab)) for _ in range(perm)]
    return obs, float(np.mean([v >= obs for v in null])), len(g), len(x)


for key in ("job", "tn", "h"):
    print(key, "eta2 %.3f p %.4f groups %d n %d" % eta(NG, key))
c = np.array([r["cold"] for r in NG])
print("cold p25/p50/p75 k", np.percentile(c, [25, 50, 75]) / 1e3)
J = collections.defaultdict(list)
for r in NG:
    J[r["job"]].append(r["cold"])
allJ = collections.Counter(r["job"] for r in R)
rank = []
for k in allJ:
    v = J.get(k, [])
    m = float(np.median(v)) if len(v) >= 3 else float("nan")
    rank.append((k, allJ[k], len(v), m))
rank.sort(key=lambda x: -(x[1] * (x[3] if x[3] == x[3] else 0)))
print("job runs_all runs_nogap med_cold runs*med/total_cw")
for k, a, b, m in rank[:10]:
    print("%-34s %4d %4d %7.1fk %.3f" % (k[:34], a, b, m / 1e3, a * (m if m == m else 0) / tot_cw))
print("top3 share", round(sum(a * m for k, a, b, m in rank[:3] if m == m) / tot_cw, 3))
print("all-jobs runs*med cold share", round(sum(a * m for k, a, b, m in rank if m == m) / tot_cw, 3))
pa = [r for r in R if r["job"].startswith("physics-agent") and r["n"] <= 2]
print("physics short n", len(pa), "cw med", np.median([r["cw"] for r in pa]) if pa else None,
      "cr med", np.median([r["cr"] for r in pa]) if pa else None, "cr==0", sum(r["cr"] == 0 for r in pa))
print("distinct tool hashes", len(set(r["tn"] for r in R)), "sysprompt hashes", len(set(r["h"] for r in R)))
