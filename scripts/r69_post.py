import json
from pathlib import Path
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r62_run.py").read().split("def evalset")[0]
g = {}
exec(compile(src, "r62_head", "exec"), g)
np, T, first, vec, m_pool, te, sec = (g[k] for k in ["np", "T", "first", "vec", "m_pool", "te", "sec"])
import sqlite3
from pathlib import Path as P
RT = {}
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{P.home()}/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    for tcid, ts in c.execute("select tool_call_id, timestamp from messages where role='tool' and tool_call_id is not null and active=1"):
        RT[(p, tcid)] = ts
GRID = {"primary": None, "config": (0.168, 0.05, 0.02), "guards0.02": "g", "equal": (1, 1, 1)}



import collections
f_=first
def post(rows,name):
    f=first(rows); rr=[r for r,k in zip(rows,f|np.array([r["cls"] is None for r in rows])) if k]
    pp=m_pool.predict_proba(vec.transform([T.text(r) for r in rr]))[:,1]; n=len(rr); k=int(0.10*n)
    o=np.lexsort((np.arange(n),-pp))[:k]; fire=np.zeros(n,bool); fire[o]=True
    raw=[(RT[(r["profile"],r["tcid"])]-r["ts"])/3600 if (r["profile"],r["tcid"]) in RT else None for r in rr]
    cl=[r["cls"] for r in rr]
    print("==",name)
    P=[(c,d,fi) for c,d,fi in zip(cl,raw,fire) if c]
    print("neg dur",sum(1 for c,d,_ in P if d is not None and d<0),"zero",sum(1 for c,d,_ in P if d==0),"missing by class",dict(collections.Counter(c for c,d,_ in P if d is None)))
    byc=collections.defaultdict(list)
    for c,d,fi in P:
        if d is not None: byc[c].append((d,fi))
    for c,v in sorted(byc.items()):
        tot=sum(d for d,_ in v); got=sum(d for d,fi in v if fi)
        print(f"{c:22s} n={len(v):3d} max_h={max(d for d,_ in v):.3f} hours={tot:.2f} caught={got:.2f} cnt_rec={sum(fi for _,fi in v)/len(v):.2f} hr_rec={got/tot if tot else 0:.2f} mean_h_caught={np.mean([d for d,fi in v if fi] or [0]):.3f} mean_h_missed={np.mean([d for d,fi in v if not fi] or [0]):.3f}")
    ds=sorted((d for _,d,_ in P if d is not None),reverse=True); print("top5 share",sum(ds[:5])/sum(ds),"total",sum(ds))
post(te,"test"); post(sec,"r23+r60")
dup=0
for p in ("tek","poteto","pc"):
    c=sqlite3.connect(f"file:{P.home()}/.hermes/profiles/{p}/state.db?mode=ro",uri=True)
    dup+=c.execute("select count(*) from (select tool_call_id from messages where role='tool' and tool_call_id is not null and active=1 group by 1 having count(*)>1)").fetchone()[0]
print("dup tool_call_ids",dup)
