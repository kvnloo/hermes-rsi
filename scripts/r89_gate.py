"""r89: gate counts from the live decisions log (immutable read, lower bound). Usage: python3 -I r89_gate.py"""
import sqlite3
import time

c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi/data.db?immutable=1", uri=True)
tables = [r[0] for r in c.execute("select name from sqlite_master where type='table'")]
print(time.strftime("%FT%TZ", time.gmtime()), "tables", tables)
for t in tables:
    cols = [r[1] for r in c.execute(f"pragma table_info({t})")]
    print(t, cols, c.execute(f"select count(*) from {t}").fetchone()[0])
    if "fired" in cols:
        print("fired", c.execute(f"select sum(fired), count(distinct case when fired then session_id end) from {t}").fetchone())
        if "platform" in cols:
            print(c.execute(f"select platform, count(*), sum(fired), max(ts) from {t} group by platform").fetchall())

import os

for root in ("/Users/kvn/.cache/huggingface/hub", "/Users/kvn/.hermes/profiles/poteto/home/.cache/huggingface/hub"):
    p = root + "/models--sentence-transformers--all-MiniLM-L6-v2"
    try:
        os.stat(p)
        print("exists", p)
    except OSError as e:
        print(type(e).__name__, p)
