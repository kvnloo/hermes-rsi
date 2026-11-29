"""r27: A/B sample-ratio + assignment integrity on live decisions log (read-only). usage: python -I r27_srm.py <db>
Prereg: tracks/velocity/results/r27_prereg.md (written after seeing 92 control / 60 treat rows)."""
import sqlite3, sys, hashlib, json
from math import comb

db = sys.argv[1]
c = sqlite3.connect("file:" + db + "?mode=ro", uri=True)
rows = c.execute("select session_id,ts,arm,fired,version,platform,evidence_present,n_changed,p,mode from decisions").fetchall()


def arm_of(s, f=0.5):
    return "treat" if int(hashlib.sha256(s.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF < f else "control"


def binom2(k, n):
    pk = comb(n, k)
    return min(1.0, sum(comb(n, i) for i in range(n + 1) if comb(n, i) <= pk) / 2 ** n)


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    m = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** .5) / d
    return round(m - h, 3), round(m + h, 3)


out = {"rows": len(rows)}
sess = {}
for r in rows:
    sess.setdefault(r[0], set()).add(r[2])
n = len(sess)
t = sum("treat" in v for v in sess.values())
out.update(sessions=n, both_arms=sum(len(v) > 1 for v in sess.values()), treat_sessions=t,
           treat_share=round(t / n, 3), binom_p=round(binom2(t, n), 4), wilson=wilson(t, n))
out["hash_mismatch_rows"] = sum(arm_of(r[0]) != r[2] for r in rows)
for key, idx in (("version", 4), ("platform", 5)):
    d = {}
    for r in rows:
        d.setdefault(str(r[idx]), set()).add((r[0], r[2]))
    out["by_" + key] = {k: {a: len({s for s, x in v if x == a}) for a in ("treat", "control")} for k, v in d.items()}
for a in ("treat", "control"):
    ss = [s for s, v in sess.items() if a in v]
    out["rows_per_session_" + a] = round(sum(r[2] == a for r in rows) / max(1, len(ss)), 2)
treat = [r for r in rows if r[2] == "treat"]
lf = max(r[1] for r in treat if r[3])
after = [r for r in treat if r[1] > lf]
out.update(last_fire_ts=lf, treat_after_last_fire=len(after), last_row_ts=max(r[1] for r in rows),
           after_evidence_present={str(k): sum(r[6] == k for r in after) for k in (0, 1, None)},
           treat_missing_total=sum(r[6] == 0 for r in treat), treat_missing_fired=sum(r[6] == 0 and bool(r[3]) for r in treat))
fv = {}
for r in treat:
    x = fv.setdefault(str(r[4]), [0, 0, 0])
    x[0] += 1
    x[1] += bool(r[3])
    x[2] += (r[6] == 0)
out["treat_by_version[rows,fired,missing]"] = fv
print(json.dumps(out, indent=1))
