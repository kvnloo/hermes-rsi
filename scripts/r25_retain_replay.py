import json, statistics as s
d = json.load(open('/Volumes/sandbox/tek/rsi-lab/tracks/velocity/results/r8b_jepa_refresh.json'))
for arm in ('mse', 'nce'):
    b, v = d[arm + '_base'], d[arm + '_var']
    for n in (3, 5):
        bm = s.mean(x[0] for x in b[:n]); vm = s.mean(x[0] for x in v[:n])
        t2 = s.mean(x[1] for x in v[:n]) - s.mean(x[1] for x in b[:n])
        print(arm, 'seeds', n, 'base %.4f var %.4f diff %+.4f' % (bm, vm, vm - bm),
              'PASS' if vm >= bm - 0.005 else 'REJECT', 'T2top1 diff %+.3f' % t2)
    print(arm, 'per-seed T1 diff', ['%+.4f' % (x[0] - y[0]) for x, y in zip(v, b)])
