"""r19 post hoc (not prereg): warm-read estimate W per job, low-mode membership, job x tool-hash crosstab."""
import sqlite3, numpy as np, collections
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
S = db.execute("select id,started_at,cache_write_tokens,cache_read_tokens,api_call_count,title,tool_names from sessions "
               "where source='cron' and model='claude-opus-5-5' and started_at>=1795336911.9 and started_at<=1795953351.5 "
               "and api_call_count>0").fetchall()
med = np.median([s[1] for s in S]); L = [s for s in S if s[1] >= med]
R = []
for sid, st, cw, cr, n, t, tn in L:
    ms = db.execute("select role,coalesce(length(content),0)+coalesce(length(tool_calls),0),timestamp from messages "
                    "where session_id=? order by timestamp,id", (sid,)).fetchall()
    first = True; app = 0.0; lastA = None; gap = False; reads = 0.0; pref_app = 0.0
    for role, ln, ts in ms:
        x = ln / 3.5
        if role == "assistant":
            if lastA is not None and ts - lastA > 300: gap = True
            if not first: reads += pref_app  # appended content before this later call is read from cache on its next call (approx)
            lastA = ts
            if first: first = False
            else: app += x; pref_app += x
        elif not first:
            app += x; pref_app += x
    cold = cw - app
    # approx: calls 2..n each read (cold_prefix + appended so far); W = warm prefix read on call 1
    R.append(dict(job=(t or "(untitled)").split(" · ")[0], tn=tn, n=n, cw=cw, cr=cr, cold=cold, app=app, reads=reads, gap=gap))
NG = [r for r in R if not r["gap"]]
# W: cr ~ (n-1)*cold_prefix + sum_prefix_appended + W ; cold prefix ~ cold (cw-app) approx incl warm part -> treat cold as written part only
J = collections.defaultdict(list)
for r in NG:
    W = r["cr"] - (r["n"] - 1) * r["cold"] - r["reads"]
    J[r["job"]].append((W, r["n"], r["cold"]))
print("job  runs  med_W_k  med_cold_k  (W = cr-(n-1)cold-appended reads; rough)")
for k, v in sorted(J.items(), key=lambda kv: -len(kv[1]))[:12]:
    print("%-34s %4d %7.1fk %7.1fk" % (k[:34], len(v), np.median([w for w, _, _ in v]) / 1e3, np.median([c for _, _, c in v]) / 1e3))
low = [r for r in NG if r["cold"] < 30000]
c = collections.Counter(r["job"] for r in low)
print("no-gap sessions cold<30k:", len(low), "of", len(NG)); print(c.most_common(6))
lp = sum(v for k, v in c.items() if k.startswith("limitless") or k.startswith("physics"))
print("share from limitless+physics", round(lp / max(1, len(low)), 3))
for nm in ("physics-agent bench orchestrator (", "limitless-factory"):
    sub = [r for r in NG if r["job"].startswith(nm[:12])]
    for ncall in ("n==1", "n==2", "n>=3"):
        s2 = [r for r in sub if eval(ncall.replace("n", "r['n']"))]
        if s2: print(nm[:12], ncall, len(s2), "cw", np.median([r["cw"] for r in s2]), "cr", np.median([r["cr"] for r in s2]))
X = collections.defaultdict(set); H = collections.defaultdict(set)
for r in R: X[r["job"]].add(r["tn"]); H[r["tn"]].add(r["job"])
print("jobs->hashes", {k[:14]: len(v) for k, v in X.items()})
print("hash->jobs", [len(v) for v in H.values()])
