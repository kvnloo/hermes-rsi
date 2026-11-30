"""r85: tight pipe-masked timeout rule (see r85_prereg.md). state.db read-only."""
import collections
import json
import random
import re
import sqlite3
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sidecar"))
from rsi_sidecar.toolfail import classify  # noqa: E402

CUT = 1796017143
LAB = Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results")
QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", re.S)
WORD = re.compile(r"(?<![\w\-./=])g?timeout(?![\w\-=:.])")
HEAD = re.compile(r"(?<![\w\-./=])g?timeout\s+(\d+(?:\.\d+)?)([smhd]?)(?=\s)")
LOOP = re.compile(r"(?<![\w\-.])(sleep|for|while|until)(?![\w\-.=])")
FOLLOW = re.compile(r"\btail\s+(?:\S+\s+)*?-\w*[fF]\b|--follow\b|\blogs\s+(?:\S+\s+)*?-f\b|"
                    r"\bjournalctl\b[^|;]*\s-f\b|\blog\s+stream\b|(?<![\w\-./])(ping|nc|ncat|socat|tcpdump|"
                    r"dns-sd|fswatch|inotifywait|watch|top|yes|uvicorn|vite|serve)(?![\w\-./=])|"
                    r"http\.server|\brun\s+dev\b")
REDIR = re.compile(r"\d?>&\d|&>")
PIPE1 = re.compile(r"(?<!\|)\|(?!\|)")


def decode(s):
    try:
        return json.JSONDecoder().raw_decode(s)
    except Exception:
        return None, 0


def parse(cmd):
    """Return (limit_s, quote-blanked text after the timeout) or None."""
    bare = QUOTED.sub(" Q ", cmd)
    m = HEAD.search(bare)
    if not m or len(WORD.findall(cmd)) != 1 or LOOP.search(cmd):
        return None
    limit = float(m.group(1)) * {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}[m.group(2)]
    if limit < 10:
        return None
    return limit, REDIR.sub(" ", bare[m.end():].rstrip())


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


base, new, follow, truth = [], [], [], []
placebo = collections.Counter()
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    calls = {}
    q = ("select session_id, timestamp, tool_calls from messages where role='assistant' "
         "and tool_calls is not null and active=1")
    for sid, ts, tcs in c.execute(q):
        try:
            lst = json.loads(tcs)
            for tc in lst:
                f = tc.get("function", {})
                calls[tc.get("id") or tc.get("call_id")] = (
                    sid, ts, f.get("name", ""), f.get("arguments") or "", len(lst))
        except Exception:
            continue
    q = ("select tool_call_id, content, timestamp from messages where role='tool' "
         "and tool_call_id is not null and active=1 and timestamp<?")
    for tcid, content, rts in c.execute(q, (CUT,)):
        if tcid not in calls:
            continue
        sid, ts, name, args, ncalls = calls[tcid]
        row = {"sid": f"{p}:{sid}", "ts": ts, "rts": rts}
        cls = classify(content)
        if cls == "tool_timeout":
            base.append(row)
        if name != "terminal" or ncalls != 1:
            continue
        d, end = decode(content or "")
        if not isinstance(d, dict) or "approval" in d:
            continue
        try:
            cmd = str(json.loads(args).get("command") or "")
        except Exception:
            continue
        got = parse(cmd)
        if not got:
            continue
        limit, tail = got
        el = rts - ts
        if limit - 5 <= el < limit:
            win = "lo"
        elif limit <= el <= limit + 5:
            win = "in"
        elif limit + 5 < el <= limit + 10:
            win = "hi"
        else:
            continue
        isf = bool(FOLLOW.search(cmd))
        row = dict(row, limit=limit, elapsed=el, command=cmd, exit_code=d.get("exit_code"),
                   out_tail=str(d.get("output") or "")[-700:], profile=p)
        if not re.search(r"[|;&\n]", tail):
            if win == "in" and not isf:
                truth.append(row)
        elif (PIPE1.search(tail) and d.get("exit_code") == 0 and cls is None
              and not classify(content[:end])):
            if isf:
                if win == "in":
                    follow.append(row)
                continue
            placebo[win] += 1
            if win == "in":
                new.append(row)

bs, ns = {r["sid"] for r in base}, {r["sid"] for r in new}
print("baseline", len(base), len(bs))
assert abs(len(base) / 714 - 1) <= 0.02 and abs(len(bs) / 541 - 1) <= 0.02, "baseline drift"
sids = sorted(bs | ns)
b = np.array([s in bs for s in sids], float)
rng = np.random.default_rng(1)
boot = []
for _ in range(2000):
    i = rng.integers(0, len(sids), len(sids))
    boot.append((len(i) - b[i].sum()) / b[i].sum())
n124 = sum(r["exit_code"] == 124 for r in truth)
res = {
    "cut": CUT, "base_rows": len(base), "base_sessions": len(bs),
    "new_rows": len(new), "new_sessions": len(ns), "new_only_sessions": len(ns - bs),
    "R": len(ns - bs) / len(bs), "ci": [float(x) for x in np.percentile(boot, [2.5, 97.5])],
    "truth_n": len(truth), "truth_124": n124, "precision": n124 / len(truth) if truth else None,
    "truth_exit_codes": dict(collections.Counter(str(r["exit_code"]) for r in truth)),
    "placebo": dict(placebo), "follower_rows_in": len(follow),
    "hours_base": hours(base), "hours_union": hours(base + new), "hours_new": hours(new),
}
LAB.mkdir(exist_ok=True)
(LAB / "r85_out.json").write_text(json.dumps(res, indent=1))
seen = {(r["sid"], r["ts"]) for r in json.loads((LAB / "r84_masked_sample.json").read_text())}
pool = sorted((r for r in new if (r["sid"], r["ts"]) not in seen), key=lambda r: (r["ts"], r["sid"]))
random.seed(1)
samp = random.sample(pool, min(20, len(pool)))
(LAB / "r85_sample_blind.json").write_text(json.dumps(
    [{"i": k, "command": r["command"], "out_tail": r["out_tail"]} for k, r in enumerate(samp)], indent=1))
(LAB / "r85_sample_full.json").write_text(json.dumps(samp, indent=1))
(LAB / "r85_truth.json").write_text(json.dumps(truth, indent=1))
print(json.dumps(res, indent=1))
