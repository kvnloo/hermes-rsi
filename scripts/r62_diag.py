import gzip, json, sys, collections
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from pathlib import Path
import numpy as np
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
sp = json.load(open(W / "toolfail_split.json"))
rd = lambda p: [json.loads(l) for l in gzip.open(p, "rt")]
allr = rd(W / "toolfail_rows.jsonl.gz")
tr = [r for r in allr if r["ts"] <= sp["until"] and r["started"] < sp["cutoff"]]
te = [r for r in allr if r["ts"] <= sp["until"] and r["started"] >= sp["cutoff"]]
def firsts(rows, c):
    seen=set();n=0
    for r in rows:
        if r["cls"]==c:
            k=(r["profile"],r["sid"],c)
            if k not in seen: n+=1; seen.add(k)
    return n
for name,rows in [("train",tr),("test",te),("r23",rd(W/"r23_rows.jsonl.gz")),("r60",rd(W/"r60_rows.jsonl.gz"))]:
    print(name,len(rows),"tool_timeout rows",sum(r["cls"]=="tool_timeout" for r in rows),"first-in-session",firsts(rows,"tool_timeout"),
          "approval first",firsts(rows,"approval_timeout"))
tt=[r for r in tr if r["cls"]=="tool_timeout"]
print("train tt n",len(tt),"args==500",np.mean([len(r["args"])>=500 for r in tt]))
print(collections.Counter(r["tool"] for r in tt).most_common(8))
print(collections.Counter((r["tool"]) for r in tr).most_common(8))
for r in tt[:6]: print(r["tool"],r["source"],r["args"][:200].replace("\n"," "))
