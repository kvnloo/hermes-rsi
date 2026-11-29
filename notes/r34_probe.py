import sqlite3, datetime, collections
HOME="/Users/kvn/.hermes/profiles/"
SRC=("gui","tui","local","acp","api_server","desktop")
T0=datetime.datetime(2026,11,20,tzinfo=datetime.timezone.utc).timestamp()
tot=collections.Counter(); ex=[]
for prof in ("tek","poteto","pc"):
    db=sqlite3.connect(f"file:{HOME}{prof}/state.db?mode=ro",uri=True)
    for sid,src in db.execute(f"select id,source from sessions where started_at>=? and source in ({','.join('?'*len(SRC))})",(T0,)+SRC):
        prev=None
        for mid,role,c,tc,ts in db.execute("select id,role,content,tool_calls,timestamp from messages where session_id=? order by id",(sid,)):
            if role=="user":
                tot[prof,"user"]+=1
                if prev and prev[0]=="user":
                    tot[prof,"uu"]+=1; ex.append((prof,sid,ts-prev[2],len(prev[1]),len(c or "")))
                prev=("user",c or "",ts)
            elif role=="assistant": prev=("assistant",c,ts)
print(tot)
g=[e[2] for e in ex]; print(len(g), sum(g)/3600, sorted(g)[len(g)//2] if g else 0); print(sum(1 for x in g if x>=120), sum(x for x in g if x>=120)/3600)
