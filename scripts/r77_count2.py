import json, re, collections
W='/Volumes/sandbox/tek/rsi-lab/work/velocity/'
r=[json.loads(l) for l in open(W+'turns.jsonl')]
lab=json.load(open(W+'labels.json'))
CUT='2026-11-13T00:14:42'
vc=re.compile(r'(pytest|npm (run )?test|go test|cargo test|make test|unittest|\bruff\b|\btsc\b|\bcurl\b|\bjest\b|vitest|py_compile|bash -n)')
res=re.compile(r'(\d+ passed|\b0 failed|all tests pass|tests? pass|HTTP/\S+ 200|exit(ed)? (code )?0)',re.I)
rows=collections.defaultdict(lambda:[0,0,0,0,0])
for x in r:
    a=x['agent'];tr=x['started']<CUT;lb=x['key'] in lab
    c=rows[a];c[0]+=1
    shell=any(t.lower() in('bash','terminal','exec','exec_command','shell') for t in x['tools'])
    c[1]+=shell
    v=bool(vc.search(x['reply']));c[2]+=v
    c[3]+=bool(res.search(x['reply']))
    c[4]+=(v and lb and tr)
print('agent n shell verifycmd resultmarker verifycmd&labeled&train')
for a,c in sorted(rows.items(),key=lambda k:-k[1][0]): print(a,c)
print('total labeled',sum(x['key'] in lab for x in r),'train labeled',sum(x['key'] in lab and x['started']<CUT for x in r),'test labeled',sum(x['key'] in lab and x['started']>=CUT for x in r))
tests=[x for x in r if x['key'] in lab and x['started']>=CUT and vc.search(x['reply'])]
print('test labeled with verify cmd',len(tests),'pos',sum(lab[x['key']]==1 for x in tests))
