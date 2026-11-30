import json, sys
import numpy as np, scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
work = sys.argv[1]
cut = json.load(open(work + '/harness.json'))['cutoff'][:19]
L = json.load(open(work + '/labels.json'))
R = [json.loads(l) for l in open(work + '/turns.jsonl')]
R = [r for r in R if r['key'] in L]
z = np.load(work + '/emb.npz'); assert list(z['keys']) == [r['key'] for r in R]
# tool counts as in model.py
import collections
vocab = [t for t, _ in collections.Counter(x for r in R for x in r['tools']).most_common(60)]
idx = {t: i for i, t in enumerate(vocab)}
T = np.zeros((len(R), 62), np.float32)
for i, r in enumerate(R):
    for n in r['tools']: T[i, idx.get(n, 60)] += 1
    T[i, -1] = len(r['tools'])
T = np.log1p(T) if False else T
te_m = np.array([r['started'][:19] >= cut for r in R]); tr_m = ~te_m
y = np.array([L[r['key']] for r in R]); sid = np.array([r['sid'] for r in R])
def recall_at(yy, p, f=0.10):
    k = max(1, int(len(p) * f)); return yy[np.argsort(-p)[:k]].sum() / max(1, yy.sum())
# gate (harness.py T3 'base emb'); note harness tool_counts may be log-scaled: use sidecar function directly
sys.path.insert(0, 'sidecar')
from rsi_sidecar import model as M
class T_: pass
turns = []
for r in R:
    t = T_(); t.tools = r['tools']; turns.append(t)
vocab2 = M.tool_vocab(turns); tools = M.tool_counts(turns, vocab2)
xb = np.hstack([z['ask'], z['reply'], tools])
g = LogisticRegression(C=0.3, max_iter=4000, class_weight='balanced').fit(xb[tr_m], y[tr_m]).predict_proba(xb[te_m])[:, 1]
tr = [r for r, m in zip(R, tr_m) if m]; te = [r for r, m in zip(R, te_m) if m]
ytr, yte = y[tr_m], y[te_m]
def feats(fit_rows, rows_list, v1, v2):
    return [sp.hstack([v1.transform([r['ask'][:2000] for r in rs]), v2.transform([r['reply'][-1000:] for r in rs])]).tocsr() for rs in rows_list]
mk = lambda: TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=3, max_features=60000, sublinear_tf=True)
grp = np.array([r['sid'] for r in tr]); cvs = {}
for C in (0.3, 1, 3):
    a = []
    for a_i, b_i in GroupKFold(5).split(np.zeros(len(tr)), ytr, grp):
        v1, v2 = mk().fit([tr[i]['ask'][:2000] for i in a_i]), mk().fit([tr[i]['reply'][-1000:] for i in a_i])
        Xa, Xb = feats(None, [[tr[i] for i in a_i], [tr[i] for i in b_i]], v1, v2)
        p = LogisticRegression(C=C, max_iter=2000, class_weight='balanced').fit(Xa, ytr[a_i]).decision_function(Xb)
        a.append(roc_auc_score(ytr[b_i], p))
    cvs[C] = float(np.mean(a))
C = max(cvs, key=cvs.get)
v1, v2 = mk().fit([r['ask'][:2000] for r in tr]), mk().fit([r['reply'][-1000:] for r in tr])
Xtr, Xte = feats(None, [tr, te], v1, v2)
s = LogisticRegression(C=C, max_iter=2000, class_weight='balanced').fit(Xtr, ytr).decision_function(Xte)
sd = np.array([r['sid'] for r in te]); us = np.unique(sd); ix = {u: np.where(sd == u)[0] for u in us}
rng = np.random.default_rng(0); d = []
for _ in range(1000):
    i = np.concatenate([ix[u] for u in rng.choice(us, len(us))])
    if yte[i].min() == yte[i].max(): continue
    d.append(roc_auc_score(yte[i], s[i]) - roc_auc_score(yte[i], g[i]))
out = dict(n=int(len(te)), pos=int(yte.sum()), sessions=len(us), cv_auc=cvs, C=C, auc_gate=roc_auc_score(yte, g), auc_joint=roc_auc_score(yte, s),
           delta=roc_auc_score(yte, s) - roc_auc_score(yte, g), ci=[float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
           rec_gate=float(recall_at(yte, g)), rec_joint=float(recall_at(yte, s)), train_test_session_overlap=len(set(grp) & set(sd)))
json.dump(out, open('results/r71_out.json', 'w'), indent=1); print(json.dumps(out, indent=1))
