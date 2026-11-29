"""Round 9: days-to-power for a tek vs poteto A/B. usage: python -I r9_power.py <turns.jsonl> <out.json>  (see results/r9_prereg.md)"""
import json, sys, collections, sqlite3, datetime as dt
from math import comb
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from r6_common import *

U = [t for t in load_units(sys.argv[1]) if t["clean"] and not t["steer"] and t["prof"] in ("tek", "pc")]
W = [t for t in U if t["next_real"]]
miss = [t for t in W if not ev(t["tools"], "lookup")]
day = lambda t: dt.datetime.fromtimestamp(t["end"], dt.timezone.utc).strftime("%Y-%m-%d")
bad = ("2026-11-20", "2026-11-21", "2026-11-29")
per = collections.Counter(day(t) for t in miss if day(t) not in bad)
days = sorted(per)
d0, d1 = dt.date.fromisoformat(days[0]), dt.date.fromisoformat(days[-1])
span = (d1 - d0).days + 1
rate14 = sum(per.get((d1 - dt.timedelta(k)).isoformat(), 0) for k in range(14)) / 14
rate_all = sum(per.values()) / span
wk = [sum(per.get((d0 + dt.timedelta(s + k)).isoformat(), 0) for k in range(7)) / 7 for s in range(max(1, span - 6))]
sess = collections.Counter((t["prof"], t["sid"]) for t in miss)
m = sum(sess.values()) / len(sess)
p1, d, za, zb, rho, att = 0.26, 0.10, 1.96, 0.8416, 0.1, 0.73


def n_arm(de):
    return (za + zb) ** 2 * (p1 * (1 - p1) + (p1 - de) * (1 - p1 + de)) / de ** 2


deff = 1 + (m - 1) * rho
n0 = n_arm(d)
n1 = n_arm(d * att) * deff
out = dict(units_missing_with_next=len(miss), sessions=len(sess), mean_units_per_session=round(m, 2), design_effect=round(deff, 2),
           n_per_arm_naive=round(n0), n_per_arm_inflated=round(n1), first_day=days[0], last_day=days[-1], days_span=span,
           rate_per_day_all=round(rate_all, 2), rate_per_day_last14=round(rate14, 2),
           rate_7d_min_max=[round(min(wk), 2), round(max(wk), 2)], missing_share_of_units=round(len(miss) / len(W), 3),
           per_day=dict(sorted(per.items())))
for k, r in [("last14", rate14), ("all", rate_all), ("7d_min", min(wk)), ("7d_max", max(wk))]:
    out["days_to_power_" + k] = round(2 * n1 / r) if r else None  # total units needed = 2*n1, all units enter one arm
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi/data.db?mode=ro&immutable=1", uri=True)
rows = c.execute("select ts, arm from decisions where evidence_present=0 and ts>=strftime('%s','2026-11-22')").fetchall()
pd = 7
out["poteto_missing_since_1122"] = len(rows)
out["poteto_missing_per_day"] = round(len(rows) / pd, 2)
out["days_to_power_poteto"] = round(2 * n1 / (len(rows) / pd)) if rows else None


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
