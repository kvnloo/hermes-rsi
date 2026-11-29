"""EXPLORATORY, no valid prereg (see notes/r19.md). Round 19: is cron cold-start cache-write concentrated by job? Prereg: r19_prereg.md (top-5 jobs >=50% of late cron Opus cache_write; within-job CV of cw on first-call-dominated sessions <0.5)."""
import sqlite3, numpy as np, collections
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
S = db.execute("select started_at,cache_write_tokens,api_call_count,title,system_prompt_hash from sessions where source='cron' and model='claude-opus-5-5' and started_at>=1795336911.9 and api_call_count>0").fetchall()
med = np.median([s[0] for s in S]); L = [s for s in S if s[0] >= med]
tot = sum(s[1] for s in L)
J = collections.defaultdict(list)
for st, cw, n, t, h in L: J[(t or "(untitled)").split(" · ")[0]].append((cw, n))
rank = sorted(J.items(), key=lambda kv: -sum(c for c, _ in kv[1]))
print("late cron sessions", len(L), "cw total", tot, "jobs", len(J))
cum = 0
for i, (k, v) in enumerate(rank[:12]):
    cws = np.array([c for c, _ in v], float); one = np.array([c for c, n in v if n <= 2], float)
    cum += cws.sum()
    print(f"{i+1:2d} {k[:34]:34s} runs {len(v):3d} cw {cws.sum()/1e6:5.2f}M share {cws.sum()/tot:.3f} cum {cum/tot:.3f} med {np.median(cws)/1e3:5.1f}k CV {cws.std()/cws.mean():.2f} calls_med {np.median([n for _,n in v]):.0f} short(<=2) n={len(one)} med {np.median(one)/1e3 if len(one) else 0:.1f}k")
for K in (1,3,5,10): print("top", K, round(sum(sum(c for c,_ in v) for _, v in rank[:K]) / tot, 3))
