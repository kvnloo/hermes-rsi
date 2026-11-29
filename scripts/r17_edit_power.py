"""Round 17: r9 days-to-power re-run on edit-only units (prereg: results/r17_prereg.md, written before running).
usage: python -I r17_edit_power.py <r6_turns.jsonl> <out.json>   (cwd = worktree)"""
import json, sys, collections, datetime as dt
from math import sqrt
from scipy.stats import beta
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from r6_common import *

U = [t for t in load_units(sys.argv[1]) if t["clean"] and not t["steer"] and t["prof"] in ("tek", "pc")]
W = [t for t in U if t["next_real"]]
probe = lambda t: t["ask"].startswith("Connectivity test")
day = lambda t: dt.datetime.fromtimestamp(t["end"], dt.timezone.utc).strftime("%Y-%m-%d")
bad = ("2026-11-20", "2026-11-21", "2026-11-29")
isedit = lambda t: any(x in MUT for x in t["tools"])
pred = fit_surrogate()
for t, v in zip(W, pred([t["next_real"] for t in W])):
    t["red"] = int(v >= THRESH)
ATT, ICC0, za, zb = 0.593, 0.066, 1.96, 0.8416


def icc(units):
    g = collections.defaultdict(list)
    for t in units:
        g[(t["prof"], t["sid"])].append(t["red"])
    k, N = len(g), len(units)
    if k < 2 or N <= k:
        return None, 1.0
    gm = sum(t["red"] for t in units) / N
    msb = sum(len(v) * (sum(v) / len(v) - gm) ** 2 for v in g.values()) / (k - 1)
    msw = sum(sum((x - sum(v) / len(v)) ** 2 for x in v) for v in g.values()) / (N - k)
    n0 = (N - sum(len(v) ** 2 for v in g.values()) / N) / (k - 1)
    return (msb - msw) / (msb + (n0 - 1) * msw), sum(len(v) ** 2 for v in g.values()) / N


def n_arm(p1, de):
    de = min(de, p1 - 0.001) if de >= p1 else de
    return (za + zb) ** 2 * (p1 * (1 - p1) + (p1 - de) * (1 - p1 + de)) / de ** 2


def cp(k, n):
    return (beta.ppf(0.025, k, n - k + 1) if k else 0.0, beta.ppf(0.975, k + 1, n - k) if k < n else 1.0)


def run(units, kind, label, d=0.10, rel=False):
    miss = [t for t in units if not ev(t["tools"], kind)]
    usable = [t for t in miss if day(t) not in bad]
    udays = sorted({day(t) for t in units if day(t) not in bad})
    per = collections.Counter(day(t) for t in usable)
    rate = len(usable) / len(udays)
    sess = len({(t["prof"], t["sid"]) for t in usable})
    wins = []
    for x in udays:
        w = [(dt.date.fromisoformat(x) + dt.timedelta(k)).isoformat() for k in range(7)]
        if all(y in udays for y in w):
            wins.append(sum(per.get(y, 0) for y in w) / 7)
    k, n = sum(t["red"] for t in usable), len(usable)
    p1 = k / n if n else float("nan")
    lo, hi = cp(k, n) if n else (float("nan"),) * 2
    r, mw = icc(usable)
    out = dict(label=label, kind=kind, units=n, usable_days=len(udays), rate_per_day=round(rate, 2), sessions=sess,
               sessions_per_day=round(sess / len(udays), 2), full7_windows=[round(w, 2) for w in wins],
               red_events=k, p1=round(p1, 3), p1_ci=[round(lo, 3), round(hi, 3)], icc_measured=None if r is None else round(r, 3),
               size_weighted_cluster=round(mw, 2))
    deff = 1 + (mw - 1) * ICC0
    out["design_effect"] = round(deff, 2)
    for nm, pp in (("p1_point", p1), ("p1_lo", lo), ("p1_hi", hi)):
        dd = (0.38 * pp) if rel else d
        if pp > 0 and dd > 0:
            n1 = n_arm(pp, dd * ATT) * deff
            out[nm] = dict(p1=round(pp, 3), n_per_arm=round(n1), days=round(2 * n1 / rate) if rate else None,
                           days_windows=[round(2 * n1 / w) for w in wins if w],
                           days_r13_scaled=round(2 * n1 * 2200 / 1950 / rate) if rate else None)
    return out


Pn = [t for t in W if not probe(t)]
E = [t for t in Pn if isedit(t)]
out = dict(attenuation=ATT, icc_used=ICC0,
           repro=dict(all_units=len(U), edit_units=sum(isedit(t) for t in U),
                      r16_missing_with_next=[len([t for t in U if t["next_real"] and not ev(t["tools"], "lookup")]),
                                             len([t for t in U if t["next_real"] and not ev(t["tools"], "lookup") and isedit(t)])]),
           r9_all=run(Pn, "lookup", "r9 main repro (all units)"),
           edit_lookup=run(E, "lookup", "edit-only, kind lookup (primary)"),
           edit_run=run(E, "run", "edit-only, kind run (sens)"),
           edit_lookup_rel=run(E, "lookup", "edit-only, relative 38% MDE (sens)", rel=True),
           edit_all_days=None)
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(json.dumps(out, indent=1))
