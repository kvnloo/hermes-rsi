import sys; sys.argv=["x","/dev/null"]
exec(open("r31_run.py").read().split("cap = int")[0])
print("FR calls",int(fr.sum()),"distinct fine keys",len(set(k[0] for k,f in zip(K,fr) if f)))
N=collections.Counter(); H=collections.Counter()
for i in range(len(tr)): N[K[i][1]]+=1; H[K[i][1]]+=int(y[i])
print("full-train coarse keys that FR calls map to (n,hits over ALL train calls):")
frk=collections.Counter(K[i][1] for i in np.where(fr)[0])
for k,_ in frk.most_common(6): print(k,"FR",frk[k],"full n",N[k],"hits",H[k],"prec",round(H[k]/N[k],3))
fh=collections.defaultdict(float); fc=collections.Counter(); ft=collections.Counter(); 
for i in range(len(tr)):
    f=K[i][1][1]; fc[f]+=1; ft[f]+=int(y[i]&~fr[i]) if False else int(y[i] and not fr[i]); fh[f]+=gap[i] if (y[i] and not fr[i]) else 0
print("family: calls, non-FR timeouts, hours (gap = upper-bound proxy)")
for f in fc: print(f,fc[f],ft[f],round(fh[f],1))
t=collections.Counter()
for i in np.where(y&~fr)[0]: t[K[i][1][:3]]+=gap[i]
print("top6 coarse keys hours",[(k,round(v,1)) for k,v in t.most_common(6)],"sum",round(sum(v for _,v in t.most_common(6)),1))
