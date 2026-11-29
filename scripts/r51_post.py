# post hoc checks for r51 (not preregistered). Reuses r51_run.py with SNAP hard-coded; run from worktree root.
code = open('scripts/r51_run.py').read()
code = code.replace('SNAP = time.time()', 'SNAP = 1795984893.417981')
code = code.replace("json.dump(res, open('results/r51.json', 'w'), indent=1)", '')
exec(compile(code, 'r51_run', 'exec'))
print('=== POST HOC')
# like-for-like with r50 clean count: strict, no injection/dup window, incl last asks, no timeout filter
lfl = 0
for sid, m in S.items():
    if src.get(sid) not in STRICT: continue
    seen = set(); bounds = []
    for i, (r, ts, t) in enumerate(m):
        if r == 'user' and not INJ.match(t) and t not in seen:
            seen.add(t); bounds.append(i)
    for k, i in enumerate(bounds):
        j = bounds[k+1] if k+1 < len(bounds) else len(m)
        seg = m[i+1:j]
        if not any(x[0] == 'assistant' for x in seg): continue
        if any(x[0] == 'user' for x in seg): continue
        lfl += 1
print('like-for-like clean count (strict, no inj/dup, incl last, no timeout filter):', lfl, '(r50: 2197)')
# prefix-in-train and cosine near-duplicates
trpre = set(r[2][:1000] for r in tr)
pre_in = np.array([r[2][:1000] in trpre for r in te])
cos = (Ete @ Etr.T).max(1)
near = cos >= 0.95
print('test asks with ask[:1000] in train', int(pre_in.sum()), '; max cosine>=0.95', int(near.sum()))
srcs = np.array([src.get(r[0]) for r in te])
print('test by source', dict(collections.Counter(srcs)))
sizes = collections.Counter(tsess); big, bn = sizes.most_common(1)[0]
print('largest test session share %.3f (%d of %d)' % (bn/len(te), bn, len(te)))
def boot(m, label):
    m = np.asarray(m)
    if m.sum() < 30: print(label, 'n', int(m.sum()), 'too small'); return
    b = spearmanr(preds['base'][m], yte[m]).correlation; v = spearmanr(preds['var'][m], yte[m]).correlation
    idx = {s: np.where((tsess == s) & m)[0] for s in us}
    idx = {s: i for s, i in idx.items() if len(i)}
    ks = list(idx); rng = np.random.default_rng(1); d = []
    for _ in range(2000):
        ii = np.concatenate([idx[s] for s in rng.choice(ks, len(ks))])
        if len(ii) < 10: continue
        d.append(spearmanr(preds['var'][ii], yte[ii]).correlation - spearmanr(preds['base'][ii], yte[ii]).correlation)
    print(label, 'n', int(m.sum()), 'base %.4f var %.4f delta %.4f CI %s' % (b, v, v-b, np.percentile(d, [2.5, 97.5]).round(3).tolist()))
boot(~pre_in & ~near, 'drop prefix-in-train and cos>=0.95')
boot(~pre_in & ~near & unseen, 'same, also exact-unseen')
boot(tsess != big, 'drop largest session')
for s in sorted(set(srcs)): boot(srcs == s, 'source=' + str(s))
# length + source one-hot baseline vs variant + source one-hot
S1 = sorted(set(src.get(r[0]) for r in tr) | set(srcs))
oh = lambda R: np.array([[float(src.get(r[0]) == s) for s in S1] for r in R])
Xb_tr = np.hstack([L(tr), oh(tr)]); Xb_te = np.hstack([L(te), oh(te)])
Xv_tr = np.hstack([Etr, Xb_tr]); Xv_te = np.hstack([Ete, Xb_te])
pb = {}
for nm, A, B in (('len+src', Xb_tr, Xb_te), ('emb+len+src', Xv_tr, Xv_te)):
    best = None
    for al in (1, 10, 100, 1000, 10000):
        p = cross_val_predict(Ridge(alpha=al), A, ytr, cv=GroupKFold(5), groups=gtr)
        mse = np.mean((p-ytr)**2)
        if best is None or mse < best[0]: best = (mse, al)
    pb[nm] = Ridge(alpha=best[1]).fit(A, ytr).predict(B)
    print(nm, 'alpha', best[1], 'test Spearman %.4f' % spearmanr(pb[nm], yte).correlation)
