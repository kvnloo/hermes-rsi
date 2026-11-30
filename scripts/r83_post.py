"""Post hoc (after r83 numbers): sysgraph_guard / timer_guard rows that are really overwrite refusals
whose file path contains the guard name."""
import collections
import datetime as dt
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sidecar"))
from rsi_sidecar.toolfail import classify

CUT = dt.datetime(2026, 11, 30, 5, 30, tzinfo=dt.timezone.utc).timestamp()
n = collections.Counter()
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    q = "select content from messages where role='tool' and active=1 and timestamp<?"
    for (content,) in c.execute(q, (CUT,)):
        k = classify(content)
        if k in ("sysgraph_guard", "timer_guard"):
            n[k] += 1
            try:
                err = str(json.loads(content).get("error") or "")
            except Exception:
                err = content.lstrip()
            if err.startswith("Refusing to overwrite"):
                n[k + "_is_overwrite_refusal"] += 1
out = dict(n)
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r83_post.json").write_text(json.dumps(out))
print(out)
