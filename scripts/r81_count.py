import hashlib, collections
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r79_run.py").read().split("pos, ctrl = [], []")[0]
src = src.replace('OUT = Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r79_out.json")', 'OUT=None')
exec(src)
def h(r):
    c = HEAD.sub("", cmd_of(r).replace("\\n","\n"), count=1).strip().split()
    return c[0].split("/")[-1] if c else ""
for r in rows: r["head"] = h(r)
seen=set(); cnt=collections.Counter(); heads=collections.Counter()
for key, idxs in sess.items():
    for j,i in enumerate(idxs):
        r=rows[i]
        if r["cls"]=="tool_timeout" and r["tool"]=="terminal":
            if (key,) in seen: continue
            seen.add((key,))
            split="train" if r["started"]<sp["cutoff"] else "te"
            hs = int(hashlib.md5(str(key).encode()).hexdigest(),16)%2
            nxt=None
            for k in range(j+1,min(j+4,len(idxs))):
                b=rows[idxs[k]]
                if b["cls"] is None and b["tool"]=="terminal" and b["head"]==r["head"]: nxt=b;break
            cnt[(split,hs,"pair" if nxt else "nopair")]+=1; heads[r["head"]]+=1
print(sorted(cnt.items())); print(heads.most_common(12))
