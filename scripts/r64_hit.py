import glob, re, collections
R = '/Users/kvn/.hermes/profiles/tek/workspace/rsi-hourly/runs/'
D = collections.defaultdict(lambda: [0, 0, 0, 0])
for f in sorted(glob.glob(R + '*/PREDICTIONS-CHECK.md')):
    t = open(f).read()
    day = f.split('/')[-2][:8]
    h = len(re.findall(r'\bHIT\b', t))
    m = len(re.findall(r'\bMISS\b', t))
    s = re.findall(r'HIT\s+(\d+)\s*/\s*MISS\s+(\d+)', t)
    D[day][0] += 1
    D[day][1] += h
    D[day][2] += m
    D[day][3] += len(s)
for k, v in sorted(D.items()):
    print(k, 'files', v[0], 'HITtok', v[1], 'MISStok', v[2], 'explicit-summary', v[3])
print('total files', sum(v[0] for v in D.values()))
