import json, sqlite3
t = [json.loads(l) for l in open('/Volumes/sandbox/tek/rsi-lab/work/tokenomics/turns.jsonl')]
c = json.load(open('/Volumes/sandbox/tek/rsi-lab/work/tokenomics/harness.json'))['cutoff']
S = set()
for p in ('tek', 'poteto', 'pc'):
    d = sqlite3.connect('file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro' % p, uri=True)
    for r in d.execute('select id from sessions'):
        S.add(r[0])
h = [x for x in t if x['agent'] == 'hermes']
j = [x for x in h if x['sid'].split('hermes:', 1)[-1] in S or x['sid'] in S]
print('hermes turns whose session is in state.db', len(j), 'of', len(h), '; of those in test split', sum(x['started'] >= c for x in j))
