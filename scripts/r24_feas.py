import json, glob, re, collections
root = '/Users/kvn/.hermes/profiles/tek/workspace/rsi-hourly/runs'
import sys
bad = 0
pat = re.compile(sys.argv[1] if len(sys.argv) > 1 else r'used_pct|pct_per_h|pace_ratio|quota', re.I)
cnt = collections.defaultdict(set)
ex = {}


def walk(o, p, run):
    if isinstance(o, dict):
        for k, v in o.items():
            walk(v, p + '/' + k, run)
    elif isinstance(o, list):
        for v in o[:50]:
            walk(v, p + '[]', run)
    elif isinstance(o, (int, float)) and not isinstance(o, bool) and pat.search(p):
        key = re.sub(r'/[0-9a-f_]{6,}', '/*', p)
        cnt[key].add(run)
        ex[key] = o


fs = glob.glob(root + '/*/digest/*.json') + glob.glob(root + '/*/*/lane*.json')
for f in fs:
    run = f.split('/runs/')[1].split('/')[0]
    try:
        walk(json.load(open(f)), '', run)
    except Exception:
        bad += 1
print(len(fs), 'files', bad, 'parse failures')
for k, v in sorted(cnt.items(), key=lambda x: -len(x[1]))[:15]:
    print(len(v), k, ex[k])
