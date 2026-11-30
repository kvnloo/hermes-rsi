"""r84: count timeouts classify() labels None (see r84_prereg.md). state.db read-only."""
import collections
import json
import random
import re
import sqlite3
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sidecar"))
from rsi_sidecar.toolfail import classify, unknown_sig  # noqa: E402

CUT = 1796017143
ERR = re.compile(r"^(MCP call failed: )?(TimeoutError: )?((Command|Cell|Script) timed out after \d"
                 r"|(browser-use exec|CDP call|MCP call) timed out after)")
MARK = re.compile(r"\[Command timed out after \d+(\.\d+)?s\]\Z")
PIPE = re.compile(r"\btimeout\s+(?:-{1,2}\S+\s+)*(\d+(?:\.\d+)?)([smh]?)\s[^\n]*?(?<!\|)\|(?!\|)")
OUT = Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results")


def decode(s):
    try:
        return json.JSONDecoder().raw_decode(s)
    except Exception:
        return None, 0


base, new, masked = [], [], []
excluded = collections.Counter()
unk = collections.Counter()
scanned = 0
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    calls = {}
    q = ("select session_id, timestamp, tool_calls from messages where role='assistant' "
         "and tool_calls is not null and active=1")
    for sid, ts, tcs in c.execute(q):
        try:
            for tc in json.loads(tcs):
                f = tc.get("function", {})
                calls[tc.get("id") or tc.get("call_id")] = (sid, ts, f.get("name", ""), f.get("arguments") or "")
        except Exception:
            continue
    q = ("select tool_call_id, content from messages where role='tool' and tool_call_id is not null "
         "and active=1 and timestamp<?")
    q = q.replace("select tool_call_id, content", "select tool_call_id, content, timestamp")
    for tcid, content, rts in c.execute(q, (CUT,)):
        if tcid not in calls:
            continue
        scanned += 1
        sid, ts, name, args = calls[tcid]
        row = {"sid": f"{p}:{sid}", "ts": ts, "rts": rts, "tool": name, "args": args[:600]}
        cls = classify(content)
        if cls:
            if cls == "tool_timeout":
                base.append(row)
            continue
        d, end = decode(content or "")
        if isinstance(d, dict) and classify(content[:end]):
            continue
        s = unknown_sig(content[:end] if isinstance(d, dict) else content)
        if s:
            unk[(name, s)] += 1
        if not isinstance(d, dict):
            continue
        err = str(d.get("error") or "")
        out = str(d.get("output") or "")
        rule = None
        if ERR.search(err):
            rule = "E"
        elif name == "terminal" and d.get("exit_code") != 124 and MARK.search(out.rstrip()):
            rule = "M"
        if rule:
            if "timed out after" in args:
                excluded[rule] += 1
                continue
            new.append(dict(row, rule=rule, profile=p, error=err[:300], out_tail=out[-300:],
                            exit_code=d.get("exit_code")))
        elif name == "terminal" and d.get("exit_code") == 0:
            try:
                cmd = str(json.loads(args).get("command") or "")
            except Exception:
                continue
            m = PIPE.search(cmd)
            if m:
                limit = float(m.group(1)) * {"": 1, "s": 1, "m": 60, "h": 3600}[m.group(2)]
                if limit > 0 and rts - ts >= limit:
                    masked.append(dict(row, limit=limit, command=cmd[:300], out_tail=out[-200:]))


def hours(rows):
    by = collections.defaultdict(list)
    for r in rows:
        by[r["sid"]].append((r["ts"], r["rts"]))
    tot = 0.0
    for iv in by.values():
        end = 0.0
        for a, b in sorted(iv):
            if b > end:
                tot += b - max(a, end)
                end = b
    return tot / 3600


bs, ns = {r["sid"] for r in base}, {r["sid"] for r in new}
sids = sorted(bs | ns)
b = np.array([s in bs for s in sids], float)
u = np.ones(len(sids))
rng = np.random.default_rng(1)
boot = []
for _ in range(2000):
    i = rng.integers(0, len(sids), len(sids))
    boot.append((u[i].sum() - b[i].sum()) / b[i].sum())
res = {
    "cut": CUT, "scanned": scanned,
    "base_rows": len(base), "new_rows": len(new), "row_ratio": len(new) / len(base),
    "base_sessions": len(bs), "new_only_sessions": len(ns - bs),
    "R": len(ns - bs) / len(bs), "ci": [float(x) for x in np.percentile(boot, [2.5, 97.5])],
    "excluded_args_quote": dict(excluded),
    "new_by_rule": dict(collections.Counter(r["rule"] for r in new)),
    "new_by_tool": dict(collections.Counter(r["tool"] for r in new)),
    "new_by_profile": dict(collections.Counter(r["profile"] for r in new)),
    "new_by_msg": dict(collections.Counter(re.sub(r"[\d.]+", "#", r["error"])[:40] for r in new)),
    "hours_base": hours(base), "hours_union": hours(base + new),
    "masked_rows": len(masked), "masked_sessions": len({r["sid"] for r in masked}),
    "masked_hours": hours(masked),
    "posthoc_unk_top": [[k[0], k[1], v] for k, v in unk.most_common(30)],
}
OUT.mkdir(exist_ok=True)
(OUT / "r84_out.json").write_text(json.dumps(res, indent=1))
random.seed(1)
(OUT / "r84_sample.json").write_text(json.dumps(random.sample(new, min(30, len(new))), indent=1))
(OUT / "r84_masked_sample.json").write_text(json.dumps(random.sample(masked, min(10, len(masked))), indent=1))
print(json.dumps(res, indent=1))
