import json,collections
t=[json.loads(l) for l in open('/Volumes/sandbox/tek/rsi-lab/work/tokenomics/turns.jsonl')]
c=json.load(open('/Volumes/sandbox/tek/rsi-lab/work/tokenomics/harness.json'))['cutoff']
print(len(t), collections.Counter(x['agent'] for x in t))
te=[x for x in t if x['started']>=c]; print('test',len(te),collections.Counter(x['agent'] for x in te))
h=[x['started'] for x in t if x['agent']=='hermes']
print('hermes range',min(h),max(h)); print('max all',max(x['started'] for x in t))
