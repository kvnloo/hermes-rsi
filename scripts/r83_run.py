import collections
import datetime as dt
import json
import random
import sqlite3
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sidecar"))
from rsi_sidecar.toolfail import classify

CUT = dt.datetime(2026, 11, 30, 5, 30, tzinfo=dt.timezone.utc).timestamp()
RES = Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results")


def leading(content):
    """Leading JSON object of a content that is not valid JSON as a whole, else None."""
    s = (content or "").lstrip()
    if not s.startswith("{"):
        return None
    try:
        json.loads(content)
        return None
    except Exception:
        pass
    try:
        return json.JSONDecoder().raw_decode(s)
    except Exception:
        return None


def variant(content):
    c = classify(content)
    if c:
        return c
    d = leading(content)
    return classify(json.dumps(d[0])) if d else None


rows = []
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    calls = {}
    q = "select session_id,timestamp,tool_calls from messages where role='assistant' and tool_calls is not null and active=1"
    for sid, ts, tcs in c.execute(q):
        try:
            for tc in json.loads(tcs):
                calls[(sid, tc.get("id") or tc.get("call_id"))] = ts
        except Exception:
            continue
    q = "select session_id,tool_call_id,timestamp,content from messages where role='tool' and active=1 and timestamp<?"
    for sid, tcid, ts, content in c.execute(q, (CUT,)):
        b, v = classify(content), variant(content)
        new = bool(v and not b)
        rows.append(dict(k=(p, sid), b=b, v=v, t0=calls.get((sid, tcid)), t1=ts,
                         warn=new and "[Tool loop warning" in content, content=content if new else None))

nb = sum(r["b"] is not None for r in rows)
rec = [r for r in rows if r["v"] and not r["b"]]
per = collections.defaultdict(lambda: [0, 0])
for r in rows:
    if r["b"]:
        per[r["k"]][0] += 1
    elif r["v"]:
        per[r["k"]][1] += 1
A = np.array([per[k] for k in sorted(per)])
rng = np.random.default_rng(1)
bs = []
for _ in range(1000):
    s = A[rng.integers(0, len(A), len(A))].sum(0)
    bs.append(s[1] / s[0])
R = len(rec) / nb
lo, hi = np.percentile(bs, [2.5, 97.5])


def hours(key):
    iv = collections.defaultdict(list)
    missing = 0
    for r in rows:
        if r[key] == "tool_timeout":
            if r["t0"] is None or r["t1"] < r["t0"]:
                missing += 1
            else:
                iv[r["k"]].append((r["t0"], r["t1"]))
    tot = 0.0
    for spans in iv.values():
        end = None
        for a, b in sorted(spans):
            if end is None or a > end:
                tot += b - a
                end = b
            elif b > end:
                tot += b - end
                end = b
    return tot / 3600, missing


bc = collections.Counter(r["b"] for r in rows if r["b"])
rc = collections.Counter(r["v"] for r in rec)
out = dict(tool_rows=len(rows), labelled_base=nb, recovered=len(rec), R=R, ci=[float(lo), float(hi)], sessions=len(A),
           by_class={k: [bc[k], rc[k]] for k in sorted(set(bc) | set(rc))},
           tt_hours_base=hours("b"), tt_hours_variant=hours("v"),
           warn_share=sum(r["warn"] for r in rec) / max(len(rec), 1),
           by_profile={p: sum(r["k"][0] == p for r in rec) for p in ("tek", "poteto", "pc")},
           verdict="KEEP" if R >= 0.10 and lo > 0.05 else ("DROP" if hi < 0.05 else "INCONCLUSIVE"))
json.dump(out, open(RES / "r83_out.json", "w"), indent=1)
print(json.dumps(out, indent=1))
for r in random.Random(1).sample(rec, min(30, len(rec))):
    obj, end = leading(r["content"])
    tail = r["content"].lstrip()[end:].strip()
    print("##", r["k"][0], r["v"], "| exit", obj.get("exit_code"), "| err", str(obj.get("error"))[:100].replace("\n", " "),
          "| out", str(obj.get("output"))[-50:].replace("\n", " "), "| suffix", tail[:60].replace("\n", " "))
