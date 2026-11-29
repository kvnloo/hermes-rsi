# r24: Goal-1 metric (predictions HIT/total per day) from rsi-hourly runs/*/PREDICTIONS-CHECK.md. Read-only.
import re, glob, collections, sys
R = sys.argv[1]
day = collections.defaultdict(collections.Counter)
for f in sorted(glob.glob(R + '/runs/*/PREDICTIONS-CHECK.md')):
    d = f.split('/')[-2][:8]
    day[d]['files'] += 1
    for l in open(f):
        if l.startswith('|') and not l.startswith('|---') and not l.lower().startswith('| change'):
            v = l.strip().strip('|').split('|')[-1].strip().upper()
            k = re.match(r'(HIT|MISS|TOO-EARLY|PENDING-MERGE|PARTIAL|INCONCLUSIVE)', v)
            day[d][k.group(1) if k else 'OTHER'] += 1
tot = collections.Counter()
for d, c in sorted(day.items()):
    print(d, dict(c))
    tot.update(c)
print('TOTAL', dict(tot))
