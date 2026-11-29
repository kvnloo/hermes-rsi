import json, random
import numpy as np
W = '/Volumes/sandbox/tek/rsi-lab/work/failures/'
rows = {}
for l in open(W + 'turns.jsonl'):
    r = json.loads(l)
    rows[r['key']] = r
L = json.load(open(W + 'labels.json'))
z = np.load(W + 'emb.npz')
keys = list(z['keys'])
x = z['ask'] + z['reply']
x = x / np.linalg.norm(x, axis=1, keepdims=True)
idx = {k: i for i, k in enumerate(keys)}
cut = '2026-11-13T00:14:42'
rcut = '2026-10-30'
H = [k for k in keys if rows[k]['agent'] == 'hermes' and k in L]
post = [k for k in H if rows[k]['started'] >= cut]
pre = [k for k in H if rows[k]['started'] < cut]
ho = np.array([idx[k] for k in post])
y = np.array([L[k] for k in post])
sid = np.array([rows[k]['sid'] for k in post])
M = [k for k in pre if L[k] == 1]
R = [k for k in M if rows[k]['started'] >= rcut]
C0 = [k for k in pre if L[k] == 0 and rows[k]['started'] >= rcut]
print('heldout', len(post), 'pos', int(y.sum()), 'M', len(M), 'R', len(R), 'C0', len(C0))


def score(bank):
    b = np.array([idx[k] for k in bank])
    S = x[ho] @ x[b].T
    bs = np.array([rows[k]['sid'] for k in bank])
    S[sid[:, None] == bs[None, :]] = -1
    return np.sort(S, axis=1)[:, -3:].mean(1)


def hit(s):
    t = np.percentile(s[y == 0], 90)
    return s > t


def rec(h):
    return h[y == 1].mean()


random.seed(0)
hR, hM, hC = hit(score(R)), hit(score(M)), hit(score(C0))
hS = [hit(score(random.sample(M, len(R)))) for _ in range(20)]
rS = float(np.mean([rec(h) for h in hS]))
print('recall R %.3f M %.3f Msub %.3f C0 %.3f' % (rec(hR), rec(hM), rS, rec(hC)))
print('false-fire R %.3f M %.3f' % (hR[y == 0].mean(), hM[y == 0].mean()))
hSm = np.mean([h[y == 1] for h in hS], axis=0)
sids = sorted(set(sid))
pos_sid = sid[y == 1]
pm = hM[y == 1].astype(float)
pr = hR[y == 1].astype(float)
pc = hC[y == 1].astype(float)
rng = np.random.default_rng(0)
dMR, dMs, dRC = [], [], []
for _ in range(2000):
    pick = rng.choice(sids, len(sids))
    cnt = {s: 0 for s in sids}
    for s in pick:
        cnt[s] += 1
    w = np.array([cnt[s] for s in pos_sid], float)
    f = lambda v: (w * v).sum() / w.sum()
    dMR.append(f(pm) - f(pr))
    dMs.append(f(pm) - f(hSm))
    dRC.append(f(pr) - f(pc))


def ci(d):
    return (float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)))


out = dict(n_pos=int(y.sum()), recall=dict(R=float(rec(hR)), M=float(rec(hM)), Msub=rS, C0=float(rec(hC))),
           diff_M_R=[float(rec(hM) - rec(hR)), ci(dMR)], diff_M_Msub=[float(rec(hM) - rS), ci(dMs)],
           diff_R_C0=[float(rec(hR) - rec(hC)), ci(dRC)])
print(json.dumps(out, indent=1))
json.dump(out, open('/Volumes/sandbox/tek/rsi-lab/wt/failures/results_r41.json', 'w'), indent=1)
