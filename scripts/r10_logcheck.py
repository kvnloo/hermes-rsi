"""r10: has the live decisions log grown since r1 (150 rows, 49 evidence-missing)? read-only, immutable.
usage: python -I r10_logcheck.py <data.db>"""
import sqlite3, sys, datetime as d
s = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro&immutable=1", uri=True)
print("total", s.execute("select count(*), sum(evidence_present=0) from decisions").fetchone())
for t, a, e in s.execute("select ts,arm,evidence_present from decisions order by ts desc limit 5"):
    print(d.datetime.fromtimestamp(t, d.timezone.utc).isoformat(), a, e)
for row in s.execute("select date(ts,'unixepoch'),count(*),sum(evidence_present=0) from decisions group by 1 order by 1"):
    print(row)
