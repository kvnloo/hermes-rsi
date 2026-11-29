"""Round-4 follow-up: approval_timeout gap tier by week/profile/source; test-window-only h/7d; zero-gap rows.
Usage: python -I approval_tiers_r4.py <work_dir>"""
import collections, json, sqlite3, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import toolfail as T
work = Path(sys.argv[1])
H = Path.home() / ".hermes/profiles"
sp = json.loads((work / "toolfail_split.json").read_text())
ev = []
shown = 0
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{H / p / 'state.db'}?mode=ro", uri=True)
    src = {s: so for s, so in c.execute("select id, source from sessions")}
    calls = {}
    for mid, sid, ts, tcs in c.execute("select id, session_id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                calls[tc.get("id") or tc.get("call_id")] = (sid, ts)
        except Exception:
            pass
    for tcid, ts, content in c.execute("select tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1"):
        if tcid not in calls or T.classify(content) != "approval_timeout":
            continue
        sid, cts = calls[tcid]
        if cts > sp["until"]:
            continue
        gap = ts - cts
        ev.append((p, src.get(sid, "?"), cts, gap))
        if gap < 60 and shown < 3:
            shown += 1
            print("ZERO-GAP sample", p, src.get(sid), round(gap, 1), content[:200].replace("\n", " "))
print("approval_timeout events (classifier)", len(ev), "zero-gap(<60s)", sum(1 for e in ev if e[3] < 60))


def tier(g):
    return "<60s" if g < 60 else ("2-9min" if g < 540 else ("9-20min" if g < 1200 else "20min+"))


wk = collections.defaultdict(collections.Counter)
for p, s, cts, g in ev:
    wk[datetime.datetime.utcfromtimestamp(cts).strftime("%m-%d")][tier(g)] += 1
print("by day (utc) tier counts")
for d in sorted(wk):
    print(" ", d, dict(wk[d]))
hd = collections.defaultdict(float)
for p, s, cts, g in ev:
    hd[datetime.datetime.utcfromtimestamp(cts).strftime("%m-%d")] += g / 3600
print("hours by day", {d: round(v, 1) for d, v in sorted(hd.items())})
era = collections.defaultdict(lambda: [0, 0.0])
for p, s, cts, g in ev:
    if datetime.datetime.utcfromtimestamp(cts).strftime("%m-%d") >= "11-26":
        era[s][0] += 1
        era[s][1] += g / 3600
print("11-26+ by source [events, hours]", {k: [v[0], round(v[1], 1)] for k, v in era.items()})
zc = collections.Counter()
zs = []
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{H / p / 'state.db'}?mode=ro", uri=True)
    calls = {}
    for mid, sid, ts, tcs in c.execute("select id, session_id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                calls[tc.get("id") or tc.get("call_id")] = (ts, tc["function"]["name"])
        except Exception:
            pass
    for tcid, ts, content in c.execute("select tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1 and content like '%timed out without user response%'"):
        if tcid in calls and T.classify(content) != "approval_timeout" and ts - calls[tcid][0] < 60:
            zc[calls[tcid][1]] += 1
            if len(zs) < 5:
                zs.append((calls[tcid][1], content[:200].replace("\n", " ")))
print("phrase-containing, NOT classified approval_timeout, gap<60s by tool", dict(zc))
for z in zs:
    print("  ", z)
ps = collections.defaultdict(collections.Counter)
for p, s, cts, g in ev:
    ps[(p, s)][tier(g)] += 1
for k, v in sorted(ps.items()):
    print(" ", k, dict(v))
cut = sp["cutoff"]
for name, sel in (("pre-cutoff-start", lambda e: e[2] < cut), ("post-cutoff", lambda e: e[2] >= cut)):
    xs = [e for e in ev if sel(e)]
    if xs:
        t0, t1 = min(e[2] for e in xs), max(e[2] for e in xs)
        h = sum(e[3] for e in xs) / 3600
        print(name, "events", len(xs), "hours", round(h, 1), "span_days", round((t1 - t0) / 86400, 1), "tiers", dict(collections.Counter(tier(e[3]) for e in xs)))
print("cutoff", datetime.datetime.utcfromtimestamp(cut), "until", datetime.datetime.utcfromtimestamp(sp["until"]))
