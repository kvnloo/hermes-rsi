"""R5 orientation: what do tool_timeout events look like? Usage: python -I tt_profile_r5.py"""
import collections, json, re, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import toolfail as T
H = Path.home() / ".hermes/profiles"
C = collections.Counter(); G = collections.defaultdict(list); ex = []
for p in ("tek", "poteto", "pc"):
    rows = T.extract(str(H / p / "state.db"), p)
    for r in rows:
        if r["cls"] != "tool_timeout": continue
        try: a = json.loads(r["args"])
        except Exception: a = {}
        to = a.get("timeout") if isinstance(a, dict) else None
        key = (r["tool"], r["source"], "has_timeout" if to else "no_timeout", "bg" if (isinstance(a, dict) and a.get("background")) else "fg")
        C[key] += 1
        if len(ex) < 400: ex.append((key, to, (a.get("command") or a.get("code") or r["args"])[:90] if isinstance(a, dict) else r["args"][:90]))
for k, n in C.most_common(20): print(n, k)
import random; random.seed(1)
for e in random.sample(ex, 25): print(e)
