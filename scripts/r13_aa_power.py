"""Round 13: A/A false-positive rate + planted-effect power for the P5 tek readout.
usage: python -I r13_aa_power.py <turns.jsonl> <out.json> [reps]   (see results/r13_prereg.md)"""
import json, sys, collections, datetime as dt
import numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from r6_common import *

U = [t for t in load_units(sys.argv[1]) if t["clean"] and not t["steer"] and t["prof"] in ("tek", "pc")]
W = [t for t in U if t["next_real"] and not t["ask"].startswith("Connectivity test")]
day = lambda t: dt.datetime.fromtimestamp(t["end"], dt.timezone.utc).strftime("%Y-%m-%d")
pred = fit_surrogate()
for t, v in zip(W, pred([t["next_real"] for t in W])):
    t["red"] = int(v >= THRESH)
W = [t for t in W if not ev(t["tools"], "lookup") and day(t) not in ("2026-11-20", "2026-11-21", "2026-11-29")]
g = collections.defaultdict(list)
for t in W:
    g[(t["prof"], t["sid"])].append(t["red"])
S = [np.array(v) for v in g.values()]
print("units", len(W), "sessions", len(S), "rate", np.mean([t["red"] for t in W]))
rng = np.random.default_rng(13)
A = 0.05
Z = 1.959964


def tests(arms, ys, ns, perms=999):
    s1, n1 = ys[arms == 1].sum(), ns[arms == 1].sum()
    s0, n0 = ys[arms == 0].sum(), ns[arms == 0].sum()
    if min(n1, n0) == 0:
        return (0, 0, 0)
    p1, p0, p = s1 / n1, s0 / n0, (s1 + s0) / (n1 + n0)
    se = np.sqrt(p * (1 - p) * (1 / n1 + 1 / n0))
    naive = abs(p1 - p0) / se > Z if se > 0 else False

    def var(a, pa, na):
        m = arms == a
        e = ys[m] - pa * ns[m]
        k = m.sum()
        return k / (k - 1) * (e ** 2).sum() / na ** 2 if k > 1 else np.inf

    sec = np.sqrt(var(1, p1, n1) + var(0, p0, n0))
    clus = abs(p1 - p0) / sec > Z if np.isfinite(sec) and sec > 0 else False
    d = abs(p1 - p0)
    cnt = 0
    for _ in range(perms):
        a = rng.permutation(arms)
        m = a == 1
        if ns[m].sum() == 0 or ns[~m].sum() == 0:
            continue
        cnt += abs(ys[m].sum() / ns[m].sum() - ys[~m].sum() / ns[~m].sum()) >= d - 1e-12
    perm = (cnt + 1) / (perms + 1) <= A
    return (int(naive), int(clus), int(perm))


def sim(sessions, plant, reps, N=None):
    out = np.zeros(3)
    pc = np.mean(np.concatenate(sessions))
    q = min(1.0, 0.10 * 0.593 / pc) if plant else 0
    for _ in range(reps):
        if N is None:
            ss = sessions
        else:
            ss, tot = [], 0
            while tot < N:
                s = sessions[rng.integers(len(sessions))]
                ss.append(s)
                tot += len(s)
        arms = (rng.random(len(ss)) < 0.5).astype(int)
        ys, ns = [], []
        for s, a in zip(ss, arms):
            s = s.copy()
            if plant and a == 1:
                s[(s == 1) & (rng.random(len(s)) < q)] = 0
            ys.append(s.sum())
            ns.append(len(s))
        out += tests(arms, np.array(ys), np.array(ns))
    return (out / reps).round(3).tolist()


R = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
res = dict(units=len(W), sessions=len(S), rate=round(float(np.mean([t["red"] for t in W])), 3), reps=R,
           order="naive,cluster_robust,permutation")
res["AA_real_units"] = sim(S, False, R)
res["AA_boot_1950"] = sim(S, False, R, 1950)
for N in (1000, 1500, 1950, 2500, 3000):
    res[f"power_N{N}"] = sim(S, True, R, N)
print(json.dumps(res, indent=1))
json.dump(res, open(sys.argv[2], "w"), indent=1)
