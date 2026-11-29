import json,collections
R='/Volumes/sandbox/tek/rsi-lab/'
T=[json.loads(l) for l in open(R+'work/p7/turns.jsonl')]
L=json.load(open(R+'work/p7/labels.json'))
F=json.load(open(R+'work/velocity/labels.json'))
H=json.load(open(R+'work/velocity/harness.json'))
print(H)
ks=set(L); fk=set(F)
print('p7',len(ks),'frozen labels',len(fk),'overlap',len(ks&fk))
new=[t for t in T if t['key'] not in fk]
print('not in frozen labels',len(new))
print('cutoff',H['cutoff'])
post=[t for t in T if t['started']>H['cutoff'][:10]]
print('post-cutoff',len(post),'pos rate',sum(L[t['key']] for t in post)/max(1,len(post)))
print('post & not frozen',len([t for t in post if t['key'] not in fk]))
print('label vals',collections.Counter(L.values()))
E=None
