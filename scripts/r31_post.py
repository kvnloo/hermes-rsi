import sys; sys.argv=["x","/dev/null"]
exec(open("r31_run.py").read().split("cap = int")[0])
c=collections.Counter(); h=collections.Counter()
for i in np.where(fr)[0]: c[K[i][0]]+=1; h[K[i][0]]+=int(y[i])
print("FR calls",int(fr.sum()),"distinct fine keys",len(c)); [print(k,c[k],h[k]) for k,_ in c.most_common(6)]
c2=collections.Counter(); h2=collections.Counter()
for i in np.where(fr)[0]: c2[K[i][1]]+=1; h2[K[i][1]]+=int(y[i])
[print("coarse",k,c2[k],h2[k]) for k,_ in c2.most_common(4)]
# top non-FR timeout hours by coarse key
t=collections.Counter()
for i in np.where(y&~fr)[0]: t[K[i][1][:3]]+=gap[i]
print([(k,round(v,1)) for k,v in t.most_common(6)])
