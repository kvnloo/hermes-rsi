import json, sys
import numpy as np
from sklearn.metrics import roc_auc_score
work = sys.argv[1]
cut = json.load(open(work + '/harness.json'))['cutoff'][:19]
R = [json.loads(l) for l in open(work + '/turns.jsonl')]
tr = [r for r in R if r['started'][:19] < cut]
te = [r for r in R if r['started'][:19] >= cut]
thr = np.percentile([len(r['tools']) for r in tr], 75)
yte = np.array([len(r['tools']) >= thr for r in te], int)
for name, f in [('ask_chars', lambda r: len(r['ask'])), ('ask_words', lambda r: len(r['ask'].split()))]:
    print(name, roc_auc_score(yte, [f(r) for r in te]))
print('test pos', yte.sum(), 'of', len(te))
