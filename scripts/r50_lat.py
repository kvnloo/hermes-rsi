import sqlite3, re, random, statistics, collections, json
INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
B = [(60,'<1m'),(300,'1-5m'),(1800,'5-30m'),(7200,'30m-2h'),(1e18,'>2h')]
bk = lambda x: next(n for t,n in B if x<t)
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
src = dict(c.execute("select id,source from sessions"))
S = collections.defaultdict(list)
for sid,role,ts,content in c.execute("select session_id,role,timestamp,content from messages order by timestamp,id"):
    if src.get(sid) in ('cron','kanban'): continue
    S[sid].append((role,ts,content if isinstance(content,str) else str(content)))
asks=[]; inj_win=0; noreply=0; last=0
for sid,m in S.items():
    seen=set(); bounds=[]
    for i,(r,ts,t) in enumerate(m):
        if r=='user' and not INJ.match(t) and t not in seen:
            seen.add(t); bounds.append(i)
    for k,i in enumerate(bounds):
        j = bounds[k+1] if k+1<len(bounds) else len(m)
        seg = m[i+1:j]
        a=[x[1] for x in seg if x[0]=='assistant']
        hasinj=any(x[0]=='user' and INJ.match(x[2]) for x in seg)
        hasdup=any(x[0]=='user' and not INJ.match(x[2]) for x in seg)
        gap=max([b[1]-a_[1] for a_,b in zip(m[i:j],m[i+1:j])] or [0])
        to=1790<=gap<=1810
        islast = k+1==len(bounds)
        if not a: noreply+=1; continue
        lat=max(a)-m[i][1]
        asks.append((sid,lat,hasinj,islast,src.get(sid),hasdup,to))
        inj_win+=hasinj; last+=islast
v=[a[1] for a in asks]
cnt=collections.Counter(bk(x) for x in v)
near=sum(1 for x in v if x>=1740 and min(abs(x-1800*k) for k in range(1,9))<=60)
random.seed(0)
by=collections.defaultdict(list)
for a in asks: by[a[0]].append(a[1])
ks=list(by); meds=[]
for _ in range(1000):
    s=[x for k in random.choices(ks,k=len(ks)) for x in by[k]]
    meds.append(statistics.median(s))
meds.sort()
nl=[a[1] for a in asks if not a[3]]
out=dict(n_asks=len(v),sessions=len(by),buckets=dict(cnt),max_share=round(max(cnt.values())/len(v),3),
 median=round(statistics.median(v)),med_ci=[round(meds[25]),round(meds[974])],
 noreply_asks=noreply,last_ask_censored=last,windows_with_injection=inj_win,near_1800_multiple=near,
 near_share=round(near/len(v),3),nonlast_n=len(nl),nonlast_median=round(statistics.median(nl)),
 nonlast_buckets=dict(collections.Counter(bk(x) for x in nl)))
print(json.dumps(out,indent=1))
print('--- post hoc')
STRICT=('gui','tui','desktop','local')
def rep(name,sel):
    x=[a[1] for a in sel]
    if not x: print(name,0); return
    cn=collections.Counter(bk(y) for y in x)
    print(name,'n',len(x),'sessions',len({a[0] for a in sel}),dict(cn),'max',round(max(cn.values())/len(x),3),'median',round(statistics.median(x)))
for sname in sorted({a[4] for a in asks},key=str): rep('src='+str(sname),[a for a in asks if a[4]==sname])
rep('strict',[a for a in asks if a[4] in STRICT])
rep('strict nonlast',[a for a in asks if a[4] in STRICT and not a[3]])
rep('strict no inj/dup window',[a for a in asks if a[4] in STRICT and not a[2] and not a[5]])
print('windows inj',sum(a[2] for a in asks),'dup-absorbed',sum(a[5] for a in asks))
print('gap~1800 windows all',sum(a[6] for a in asks),'strict',sum(a[6] for a in asks if a[4] in STRICT),'in 30m-2h',sum(a[6] for a in asks if 1800<=a[1]<7200))
print('noreply asks excluded from distribution:',noreply)
n=0
for sid,m in S.items():
    if len(by.get(sid,[]))>=3 and n<3:
        n+=1; print('SESSION',sid,src.get(sid))
        for r,ts,t in m[:8]: print('  ',r,round(ts-m[0][1]),repr(t[:50]))
