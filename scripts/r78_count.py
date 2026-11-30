import json, re, sqlite3, sys, datetime, collections
W = "/Volumes/sandbox/tek/rsi-lab/work/velocity/"
turns = [json.loads(l) for l in open(W + "turns.jsonl")]
labels = json.load(open(W + "labels.json"))
H = json.load(open(W + "harness.json"))
print("harness keys", list(H)[:10])
def ts(s):
    s = re.sub(r"(\.\d{6})\d+Z$", r"\1+00:00", s.replace("Z", "+00:00") if "." not in s else s)
    s = s.replace("Z", "+00:00")
    return datetime.datetime.fromisoformat(s).timestamp()
hturn = collections.defaultdict(list)
for t in turns:
    if t["agent"] == "hermes":
        hturn[t["sid"][len("hermes:"):]].append((ts(t["started"]), t["key"]))
for v in hturn.values(): v.sort()
TEST = re.compile(r"(?:^|&&|;|\||\bcd [^;&|]*(?:&&|;))\s*(?:[\w./~-]*/)?(?:(?:python3?|uv run|poetry run)\s+-m\s+)?(?:pytest|npm (?:run )?test|go test|cargo test|make test|vitest|jest|npx (?:vitest|jest))\b")
out = {}
for prof in ("poteto", "tek"):
    db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro" % prof, uri=True)
    rows = db.execute("select id,session_id,role,tool_calls,tool_call_id,content,timestamp from messages where active=1 order by session_id,id").fetchall()
    res = {}
    for r in rows:
        if r[2] == "tool" and r[4]: res[r[4]] = r[5]
    users = collections.defaultdict(list)
    for r in rows:
        if r[2] == "user": users[r[1]].append(r[6])
    recs = []
    for r in rows:
        if r[2] != "assistant" or not r[3]: continue
        try: calls = json.loads(r[3])
        except Exception: continue
        for c in calls:
            f = c.get("function", {})
            if f.get("name") != "terminal": continue
            try: cmd = json.loads(f["arguments"]).get("command", "")
            except Exception: continue
            if not TEST.search(cmd): continue
            raw = res.get(c.get("id") or c.get("call_id"))
            ec = None
            if raw:
                try: ec = json.loads(raw).get("exit_code")
                except Exception:
                    m = re.search(r'"exit_code":\s*(-?\d+)', raw); ec = int(m.group(1)) if m else None
            # turn: latest user ts <= call ts
            us = [u for u in users[r[1]] if u <= r[6]]
            tu = max(us) if us else None
            key = None
            if tu is not None:
                for (t0, k) in hturn.get(r[1], []):
                    if abs(t0 - tu) <= 5: key = k
            recs.append(dict(sid=r[1], cmd=cmd[-300:], ec=ec, key=key, ts=r[6]))
    json.dump(recs, open("/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r78_%s_calls.json" % prof, "w"))
    n = len(recs); nec = sum(x["ec"] is not None for x in recs)
    keyed = [x for x in recs if x["key"]]
    cut = ts(H["cutoff"]); kt = {k: t0 for v in hturn.values() for (t0, k) in v}
    train = [x for x in keyed if kt[x["key"]] < cut]
    print("  train-period (before cutoff) turns with test run", len({x["key"] for x in train}), "sessions", len({x["sid"] for x in train}), "labeled", len({x["key"] for x in train if x["key"] in labels}))
    print(prof, "test calls", n, "with exit_code", nec, "sessions", len({x["sid"] for x in recs}), "keyed to turns.jsonl", len(keyed), "turns keyed", len({x["key"] for x in keyed}), "sessions keyed", len({x["sid"] for x in keyed}))
    print("  max call ts", datetime.datetime.utcfromtimestamp(max([x["ts"] for x in recs] or [0])).isoformat())
    # per turn first run verdict
    byturn = collections.defaultdict(list)
    for x in keyed: byturn[x["key"]].append(x)
    ok = sum(1 for v in byturn.values() if sorted(v, key=lambda x: x["ts"])[0]["ec"] == 0)
    anyok = sum(1 for v in byturn.values() if any(x["ec"] == 0 for x in v))
    print("  keyed turns", len(byturn), "first-run pass", ok, "any pass", anyok)
    json.dump({k: [x["ec"] for x in v] for k, v in byturn.items()}, open("/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/r78_%s_turns.json" % prof, "w"))
