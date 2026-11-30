"""R86 PREREG (committed before the first run). Train rows of the frozen split (harness.json) only; no test rows
scored; no model change. Loader and fitpred copied from r74_run.py (labelled rows started < cutoff, sorted by start,
TF-IDF char_wb ask+reply LogisticRegression, GroupKFold(5)).
Question: do exact duplicate asks across sessions inflate session-grouped train CV AUC?
Seen before this prereg: r74 grouped_all 0.6189 (test 0.547); r85 within-train dup asks 1169 of 10503 rows (all
turns) in dup groups; cross-cutoff exact ask matches 43/647 (3 at >=40 chars). No component sizes or variant AUC seen.
Baseline groups: sid. Variant groups: union-find of sid and norm(ask) (r85 norm: lowercase, non-word runs -> one
space, stripped; full string, no length floor); empty norm(ask) merges nothing (row keyed by its session only).
Metric: delta = AUC(session-grouped) - AUC(dup-grouped), pooled out-of-fold scores over all train rows (positive =
duplicates inflate CV). Baseline AUC must be 0.6189 +-0.002, asserted before any variant is computed.
Placebo (10 seeds): sessions randomly merged into groups with the same session-count profile as the variant
components; placebo delta = AUC(session) - AUC(placebo). Reported: largest component row share, five fold sizes.
CI: 1000 bootstrap reps over variant components, seed 0, 95% percentile.
KEEP (inner CV should use dup-grouped folds): delta >= +0.02 and CI lower > 0 and delta > max placebo delta.
DROP (closes exact duplicates only): CI upper < +0.02. Else INCONCLUSIVE. If the largest component exceeds 40% of
rows: INCONCLUSIVE whatever the delta.
Secondary, descriptive, no verdict: purge = baseline folds, but training rows whose non-empty norm(ask) occurs in
the held fold are removed; control removes the same number of random other training rows (seed 0).
usage: python -B r86_askdup.py <work> <out.json>"""
import json
import re
import sys

import numpy as np
import scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

work, out = sys.argv[1], sys.argv[2]
cut = json.load(open(work + '/harness.json'))['cutoff'][:19]
L = json.load(open(work + '/labels.json'))
R = [json.loads(l) for l in open(work + '/turns.jsonl')]
R = [r for r in R if r['key'] in L and r['started'][:19] < cut]
R.sort(key=lambda r: r['started'])
y = np.array([L[r['key']] for r in R])
sid = np.array([r['sid'] for r in R])
n = len(R)
mk = lambda: TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=3, max_features=60000, sublinear_tf=True)


def fitpred(a, b):
    v1, v2 = mk().fit([R[i]['ask'][:2000] for i in a]), mk().fit([R[i]['reply'][-1000:] for i in a])
    f = lambda ix: sp.hstack([v1.transform([R[i]['ask'][:2000] for i in ix]), v2.transform([R[i]['reply'][-1000:] for i in ix])]).tocsr()
    return LogisticRegression(C=0.3, max_iter=2000, class_weight='balanced').fit(f(a), y[a]).decision_function(f(b))


def cv(groups):
    s, sizes = np.zeros(n), []
    for a, b in GroupKFold(5).split(np.zeros(n), y, groups):
        s[b] = fitpred(a, b)
        sizes.append(len(b))
    return s, sizes


base, base_sizes = cv(sid)
auc_base = float(roc_auc_score(y, base))
assert abs(auc_base - 0.6189) <= 0.002, auc_base

ask = [re.sub(r"\W+", " ", r['ask'].lower()).strip() for r in R]
parent = {s: s for s in sid}


def find(s):
    while parent[s] != s:
        parent[s] = parent[parent[s]]
        s = parent[s]
    return s


first = {}
for a, s in zip(ask, sid):
    if a:
        parent[find(s)] = find(first.setdefault(a, s))
comp = np.array([find(s) for s in sid])
var, var_sizes = cv(comp)
auc_var = float(roc_auc_score(y, var))

ids = [np.where(comp == c)[0] for c in np.unique(comp)]
rng = np.random.default_rng(0)
d = []
for _ in range(1000):
    i = np.concatenate([ids[j] for j in rng.integers(0, len(ids), len(ids))])
    if y[i].min() == y[i].max():
        continue
    d.append(roc_auc_score(y[i], base[i]) - roc_auc_score(y[i], var[i]))

sessions = np.unique(sid)
profile = [len(set(sid[i])) for i in ids]
placebo = []
for seed in range(10):
    perm = np.random.default_rng(seed + 1).permutation(sessions)
    g, p = {}, 0
    for k, c in enumerate(profile):
        for s in perm[p:p + c]:
            g[s] = k
        p += c
    assert p == len(sessions)
    placebo.append(auc_base - float(roc_auc_score(y, cv(np.array([g[s] for s in sid]))[0])))

purge, ctrl, dropped = np.zeros(n), np.zeros(n), []
rng = np.random.default_rng(0)
for a, b in GroupKFold(5).split(np.zeros(n), y, sid):
    held = {ask[i] for i in b} - {''}
    hit = np.array([ask[i] in held for i in a])
    purge[b] = fitpred(a[~hit], b)
    drop = rng.choice(np.where(~hit)[0], int(hit.sum()), replace=False)
    ctrl[b] = fitpred(np.delete(a, drop), b)
    dropped.append(int(hit.sum()))

sizes = [len(i) for i in ids]
delta = auc_base - auc_var
ci = [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]
share = max(sizes) / n
verdict = ('INCONCLUSIVE' if share > 0.40 else 'KEEP' if delta >= 0.02 and ci[0] > 0 and delta > max(placebo)
           else 'DROP' if ci[1] < 0.02 else 'INCONCLUSIVE')
res = dict(n_train=n, sessions=len(sessions), components=len(ids), largest_share=share,
           largest_sessions=max(profile), merged_components=sum(c > 1 for c in profile),
           base_fold_sizes=base_sizes, var_fold_sizes=var_sizes, auc_session=auc_base, auc_dup=auc_var,
           delta=delta, ci=ci, placebo_delta=placebo, purge_dropped_per_fold=dropped,
           auc_purge=float(roc_auc_score(y, purge)), auc_purge_ctrl=float(roc_auc_score(y, ctrl)), verdict=verdict)
json.dump(res, open(out, 'w'), indent=1)
print(json.dumps(res, indent=1))
