"""r87: per-opportunity live_guard block rate after a session's first block (see r87_prereg.md)."""
import collections
import datetime as D
import gzip
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T  # noqa: E402

W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
OUT = Path("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r87_out.json")
SNAP = W / "r87_rows.jsonl.gz"
LIVE = ".hermes/hermes-agent"
READ_HEADS = {"cat", "head", "tail", "sed", "grep", "rg", "ls", "find", "wc", "cd"}
CUT = D.datetime(2026, 11, 30, 6, 0, tzinfo=D.timezone.utc).timestamp()
until = json.loads((W / "toolfail_split.json").read_text())["until"]

if not SNAP.exists():
    snap = []
    for p in ("tek", "poteto", "pc"):
        db = str(Path.home() / ".hermes/profiles" / p / "state.db")
        rows = [r for r in T.extract(db, p) if r["started"] > until and r["ts"] <= CUT]
        need = {r["tcid"] for r in rows}
        full = {}
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        for tcs, in c.execute("select tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
            try:
                for tc in json.loads(tcs):
                    k = tc.get("id") or tc.get("call_id")
                    if k in need:
                        full[k] = tc.get("function", {}).get("arguments") or ""
            except Exception:
                pass
        for r in rows:
            r["full"] = full.get(r["tcid"], r["args"])
        snap += rows
    with gzip.open(SNAP, "wt") as f:
        for r in snap:
            f.write(json.dumps(r) + "\n")
rows = [json.loads(l) for l in gzip.open(SNAP, "rt")]


def parsed(r):
    try:
        d = json.loads(r["full"])
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


bad_args = 0
for r in rows:
    a = parsed(r)
    bad_args += r["tool"] == "terminal" and not a
    if r["tool"] == "terminal":
        text = "%s\n%s" % (a.get("command") or r["full"], a.get("workdir") or "")
        r["opp"] = LIVE in text
        r["cmd"] = str(a.get("command") or r["full"])
    else:
        r["opp"] = False


def heads(cmd):
    out = []
    for seg in re.split(r"&&|\|\||;|\||\n", cmd):
        w = seg.split()
        while w and (re.match(r"^[A-Za-z_]\w*=", w[0]) or w[0] in ("do", "then", "time")):
            w = w[1:]
        if w:
            out.append(w[0])
    return out


sess = collections.defaultdict(list)
for r in rows:
    sess[(r["profile"], r["sid"])].append(r)

units, k1_all, first_opp = [], [], []
sec = collections.Counter()
for key in sorted(sess):
    v = sorted(sess[key], key=lambda r: r["ts"])
    opps = [r for r in v if r["opp"]]
    if opps:
        first_opp.append(opps[0]["cls"] == "live_guard")
    block = next((r for r in v if r["cls"] == "live_guard"), None)
    if block is None:
        continue
    sec["blocked_sessions"] += 1
    later = [r for r in opps if r["ts"] > block["ts"]]
    if later:
        k1_all.append(later[0]["cls"] == "live_guard")
    sec["blocked_sessions_with_0_later_opps"] += not later
    if len(later) < 3:
        continue
    clean = [r for r in later if r["cls"] in (None, "live_guard")]
    between = [r for r in v if block["ts"] < r["ts"] < later[0]["ts"]]
    units.append({"profile": key[0], "y": [r["cls"] == "live_guard" for r in later[:10]],
                  "yclean": [r["cls"] == "live_guard" for r in clean[:10]],
                  "read_between": any(r["tool"] in ("read_file", "search_files") and LIVE in r["full"] for r in between)})
    for r in later[:10]:
        if r["cls"] == "live_guard":
            sec["blocked_opps_k1_10"] += 1
            h = heads(r["cmd"])
            sec["blocked_opps_read_heads_only"] += bool(h) and all(x in READ_HEADS for x in h)


def primary(us, field="y"):
    us = [u for u in us if len(u[field]) >= 3]
    if not us:
        return {"units": 0}
    a = np.array([float(u[field][0]) for u in us])
    b = np.array([float(np.mean(u[field][2:10])) for u in us])
    d = b - a
    rng = np.random.default_rng(87)
    boot = d[rng.integers(0, len(d), (2000, len(d)))].mean(1)
    return {"units": len(us), "rate_k1": float(a.mean()), "rate_k3_10": float(b.mean()), "d": float(d.mean()),
            "ci": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]}


p = primary(units)
if p["units"] < 30:
    verdict = "INCONCLUSIVE"
elif p["d"] <= -0.10 and p["ci"][1] < 0:
    verdict = "DROP"
elif p["ci"][0] > -0.10:
    verdict = "KEEP"
else:
    verdict = "INCONCLUSIVE"
nlg = sum(r["cls"] == "live_guard" for r in rows)
curve = []
for k in range(10):
    y = [u["y"][k] for u in units if len(u["y"]) > k]
    curve.append({"k": k + 1, "n": len(y), "blocked": int(sum(y))})
res = {"snapshot_sha": hashlib.sha256(SNAP.read_bytes()).hexdigest()[:16], "rows": len(rows), "sessions": len(sess),
       "primary": p, "verdict": verdict, "curve": curve,
       "first_opp_all_sessions": {"n": len(first_opp), "blocked": int(sum(first_opp))},
       "k1_all_blocked_sessions": {"n": len(k1_all), "blocked": int(sum(k1_all))},
       "per_profile": {q: primary([u for u in units if u["profile"] == q]) for q in ("tek", "poteto", "pc")},
       "sensitivity_no_other_fail": primary(units, "yclean"),
       "units_read_between": int(sum(u["read_between"] for u in units)), "counts": dict(sec),
       "live_guard_rows": nlg, "live_guard_rows_that_are_opps": sum(r["cls"] == "live_guard" and r["opp"] for r in rows),
       "terminal_unparsed_args": int(bad_args), "cost_scale_hours_at_4_6s": nlg * 4.6 / 3600,
       "window_days": (max(r["ts"] for r in rows) - min(r["ts"] for r in rows)) / 86400}
OUT.write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
