import json,numpy as np
T=[json.loads(l) for l in open('turns.jsonl')]
cut="2026-11-13T00:14:42"
trn=[t for t in T if t['started']<cut]; te=[t for t in T if t['started']>=cut]
for n,S in (('train',trn),('test',te)):
    k=np.array([len(t['tools']) for t in S]); thr=np.percentile(k,90)
    print(n,'tool zeros',(k==0).mean(),'pcts50/75/90/99/100',np.percentile(k,[50,75,90,99,100]),'distinct',len(set(k.tolist())),'share>=p90',(k>=thr).mean(),'agents',sorted(set(t['agent'] for t in S)))
tra=set(t['ask'] for t in trn)
print('test ask verbatim in train',np.mean([t['ask'] in tra for t in te]))
