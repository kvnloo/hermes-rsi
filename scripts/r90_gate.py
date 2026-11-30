"""r90: wake-condition check. Decisions log (immutable read, lower bound) and offline encoder load. Counts only."""
import os
import sqlite3
import time

c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/poteto/plugin-data/rsi/data.db?immutable=1", uri=True)
q = lambda s: c.execute(s).fetchall()
print(time.strftime("%FT%TZ", time.gmtime()))
tables = [r[0] for r in q("select name from sqlite_master where type='table'")]
for t in tables:
    cols = [r[1] for r in q(f"pragma table_info({t})")]
    print(t, cols, q(f"select count(*) from {t}")[0][0])
    if "fired" in cols and "platform" in cols:
        print("fired, sessions", q(f"select sum(fired), count(distinct case when fired then session_id end) from {t}"))
        for r in q(f"select platform, count(*), sum(fired), max(ts), max(case when fired then ts end) from {t} group by platform"):
            print(" platform, rows, fired, last_ts, last_fired_ts", r)

for k in ("HF_HOME", "HF_HUB_CACHE", "XDG_CACHE_HOME", "SENTENCE_TRANSFORMERS_HOME"):
    print(k, os.environ.get(k))
os.environ["HF_HUB_OFFLINE"] = "1"
from huggingface_hub import constants

print("resolved HF_HUB_CACHE", constants.HF_HUB_CACHE)
try:
    from sentence_transformers import SentenceTransformer

    m = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")
    print("encoder load OK, dim", len(m.encode("x")))
except Exception as e:
    print("encoder load FAILED", type(e).__name__, str(e)[:300])
