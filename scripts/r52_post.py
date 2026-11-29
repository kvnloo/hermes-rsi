# post hoc checks for r52 (not preregistered). Reuses r52_run.py by exec to share state, then adds checks.
import re
src_code = open('/Volumes/sandbox/tek/rsi-lab/wt/velocity/scripts/r52_run.py').read()
src_code = src_code.replace("json.dump(res, open('/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r52.json', 'w'), indent=1)", "")
g = {}
exec(compile(src_code, 'r52_run', 'exec'), g)
import numpy as np
from scipy.stats import spearmanr
te, pb, pv, yte, isnew, full, S, post, clean = (g[k] for k in ('te', 'pb', 'pv', 'yte', 'isnew', 'full', 'S', 'post', 'clean'))
o = ~isnew
print('POST1 r51 reproduction on seen rows n', int(o.sum()), 'base %.3f var %.3f delta %.3f (r51: -0.019 0.212 0.231)' % (
    spearmanr(pb[o], yte[o]).correlation, spearmanr(pv[o], yte[o]).correlation,
    spearmanr(pv[o], yte[o]).correlation - spearmanr(pb[o], yte[o]).correlation))
print('POST2 gap flag count: all full asks', sum(1 for r in full if r[4]), 'of', len(full), '; test-session full asks', sum(1 for r in full if r[0] in {x[0] for x in te} and r[4]))
mx = max((m[-1][1] for m in S.values()), default=0); mp = max((m[-1][1] for m in g['post'].values()), default=0)
print('POST3 max ts pre-SNAP', mx, 'SNAP', g['SNAP'], 'max ts post-SNAP', mp)
# new rows composition: last-of-session
bysess = {}
for sid, ts, t, lat, gp in te: bysess.setdefault(sid, []).append(ts)
lastts = {s: max(v) for s, v in bysess.items()}
newrows = [r for r, n in zip(te, isnew) if n]
print('POST3b new rows', len(newrows), 'last-of-session among unseen test asks', sum(1 for r in newrows if r[1] == lastts[r[0]]))
