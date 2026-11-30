"""r90 post hoc (counts only): session concentration and explicit-timeout share of the 41 test fires."""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r90_run as S  # noqa: E402

tr, te, _ = S.load()
full = {}
for r in S.R.pickle.load(open(S.R.W / "r5_calls.pkl", "rb")):
    full.setdefault((r["profile"], r["sid"], r["cts"], r["args"][:500]), r["args"])
f = [r for r, x in zip(te, S.fires(te, 0.9)) if x]
by = collections.Counter((r["profile"], r["sid"]) for r in f)
explicit = sum(bool(json.loads(full[(r["profile"], r["sid"], r["ts"], r["args"])]).get("timeout")) for r in f)
tr_sleep = [r for r in tr if r["ratio"] is not None or r["cmd"] is not None]
out = {"fires": len(f), "sessions": len(by), "largest_session_fires": max(by.values()),
       "explicit_timeout_arg": explicit, "inferred_180s": len(f) - explicit,
       "other_class": dict(collections.Counter(str(r["cls"]) for r in f)),
       "train_straight_sleep_calls": len(tr_sleep), "train_with_later": sum(r["ratio"] is not None for r in tr)}
print(json.dumps(out, indent=1))
(HERE / "r90_post.json").write_text(json.dumps(out, indent=1))
