"""Round 9: days-to-power for a tek vs poteto A/B. usage: python -I r9_power.py <turns.jsonl> <out.json>  (see results/r9_prereg.md)
v2 (after advisor review): rates divide by usable days only, machine probes dropped, attenuation = sens+spec-1, measured ICC."""
import json, sys, collections, sqlite3, datetime as dt
from math import comb
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from r6_common import *

U = [t for t in load_units(sys.argv[1]) if t["clean"] and not t["steer"] and t["prof"] in ("tek", "pc")]
W = [t for t in U if t["next_real"]]
probe = lambda t: t["ask"].startswith("Connectivity test")
day = lambda t: dt.datetime.fromtimestamp(t["end"], dt.timezone.utc).strftime("%Y-%m-%d")
bad = ("2026-11-20", "2026-11-21", "2026-11-29")
pred = fit_surrogate()
for t, v in zip(W, pred([t["next_real"] for t in W])):
    t["red"] = int(v >= THRESH)
# surrogate sens/spec on labelled post-cutoff rows
cut = json.loads((WORK / "harness.json").read_text())["cutoff"]
lab = json.loads((WORK / "labels.json").read_text())
te = [json.loads(l) for l in open(WORK / "turns.jsonl")]
te = [r for r in te if r["key"] in lab and r.get("next") and r["started"] >= cut]
pv = pred([r["next"] for r in te])
yy = [lab[r["key"]] for r in te]
tp = sum(1 for p, y in zip(pv, yy) if p >= THRESH and y)
fn = sum(1 for p, y in zip(pv, yy) if p < THRESH and y)
tn = sum(1 for p, y in zip(pv, yy) if p < THRESH and not y)
fp = sum(1 for p, y in zip(pv, yy) if p >= THRESH and not y)
sens, spec = tp / (tp + fn), tn / (tn + fp)
att = sens + spec - 1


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
    r = (msb - msw) / (msb + (n0 - 1) * msw)
    return r, sum(len(v) ** 2 for v in g.values()) / N  # size-weighted cluster size


p1, d, za, zb = 0.26, 0.10, 1.96, 0.8416


def n_arm(de):
    return (za + zb) ** 2 * (p1 * (1 - p1) + (p1 - de) * (1 - p1 + de)) / de ** 2


def run(units, usable_only, label):
    miss = [t for t in units if not ev(t["tools"], "lookup")]
    keep = lambda t: (not usable_only) or day(t) not in bad
    per = collections.Counter(day(t) for t in miss if keep(t))
    udays = sorted(x for x in {day(t) for t in units} if (not usable_only) or x not in bad)
    rate = sum(per.get(x, 0) for x in udays) / len(udays)
    wins = []
    for x in udays:
        w = [(dt.date.fromisoformat(x) + dt.timedelta(k)).isoformat() for k in range(7)]
        if all(y in udays for y in w):
            wins.append(sum(per.get(y, 0) for y in w) / 7)
    r, mw = icc([t for t in miss if keep(t)])
    rho = max(r if r is not None else 0.1, 0.0)
    deff = 1 + (mw - 1) * rho
    n1 = n_arm(d * att) * deff
    return dict(label=label, units_in_rate=sum(per.values()), usable_days=len(udays), rate_per_day=round(rate, 2),
                full7_windows=[round(w, 2) for w in wins], icc=None if r is None else round(r, 3),
                size_weighted_cluster=round(mw, 2), design_effect=round(deff, 2), n_per_arm=round(n1),
                days_to_power=round(2 * n1 / rate), days_to_power_windows=[round(2 * n1 / w) for w in wins if w],
                by_src=dict(collections.Counter(t["src"] for t in miss if keep(t))))


out = dict(sens=round(sens, 3), spec=round(spec, 3), attenuation=round(att, 3), n_labelled_test=len(te), n_per_arm_naive=round(n_arm(d)),
           main=run([t for t in W if not probe(t)], True, "tek+pc, probes dropped, usable days"),
           with_probes=run(W, True, "probes kept, usable days"),
           all_days=run([t for t in W if not probe(t)], False, "probes dropped, all days (sensitivity)"))
Uf = [t for t in U if not probe(t)]
fm = [t for t in Uf if not ev(t["tools"], "lookup") and day(t) not in bad]
ud = len({day(t) for t in Uf if day(t) not in bad})
out["fires_basis_all_missing_per_day"] = round(len(fm) / ud, 2)
out["units_all_vs_with_next"] = [len(Uf), len([t for t in Uf if t["next_real"]])]

c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi/data.db?mode=ro&immutable=1", uri=True)
rows = c.execute("select ts, arm from decisions where evidence_present=0 and ts>=strftime('%s','2026-11-22')").fetchall()
out["poteto_missing_since_1122"] = len(rows)
out["poteto_missing_per_day_7d"] = round(len(rows) / 7, 2)
out["days_to_power_poteto"] = round(2 * out["main"]["n_per_arm"] / (len(rows) / 7)) if rows else None


def binom(k, n):
    return min(1.0, 2 * sum(comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n)


s = dict(c.execute("select arm, count(distinct session_id) from decisions group by arm").fetchall())
dn = dict(c.execute("select arm,count(*) from decisions group by arm").fetchall())
out["sessions_by_arm"] = s
out["binom_p_sessions"] = round(binom(s["control"], sum(s.values())), 3)
out["decisions_by_arm"] = dn
out["binom_p_decisions_naive"] = round(binom(dn["control"], sum(dn.values())), 4)
print(json.dumps(out, indent=1))
json.dump(out, open(sys.argv[2], "w"), indent=1)
