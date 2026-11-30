import json, gzip, sqlite3, collections, datetime
from pathlib import Path
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
sp = json.load(open(W / "toolfail_split.json")); print(sp)
rd = lambda p: [json.loads(l) for l in gzip.open(p, "rt")]
allr = rd(W / "toolfail_rows.jsonl.gz")
print(len(allr), sorted(allr[0].keys()))
te = [r for r in allr if r["ts"] <= sp["until"] and r["started"] >= sp["cutoff"]]
tr = [r for r in allr if r["ts"] <= sp["until"] and r["started"] < sp["cutoff"]]
fresh = rd(W / "r73_rows.jsonl.gz")
print("te", len(te), "tr", len(tr), "fresh", len(fresh), "fresh min ts", min(r["ts"] for r in fresh))
day = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%m-%d")
M = {}; stats = collections.Counter()
for prof in ("tek", "poteto", "pc"):
    c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro" % prof, uri=True)
    for tcid, content, act, ts in c.execute("select tool_call_id, content, active, timestamp from messages where role='tool' and tool_call_id is not null"):
        stats[(prof, "act", act)] += 1
        try:
            j = json.loads(content)
            M[(prof, tcid)] = (isinstance(j, dict) and "approval" in j, act, ts, (j.get("approval") if isinstance(j, dict) else None))
        except Exception:
            stats[(prof, "parsefail")] += 1
print(dict(stats))
first = {}; perday = collections.defaultdict(lambda: [0, 0])
for (prof, t), (m, a, ts, ap) in M.items():
    if m:
        first[prof] = min(first.get(prof, 1e18), ts)
    perday[(prof, day(ts))][0] += int(m); perday[(prof, day(ts))][1] += 1
print("first marker day", {p: day(v) for p, v in first.items()})
for k in sorted(perday):
    if perday[k][0]: print(k, perday[k])
for name, rows in (("te", te), ("tr", tr), ("fresh", fresh)):
    t = [r for r in rows if r["tool"] == "terminal" and r["cls"] is None]
    j = [r for r in t if (r["profile"], r["tcid"]) in M]
    mk = [r for r in j if M[(r["profile"], r["tcid"])][0]]
    print(name, "term-None", len(t), "joined", len(j), "marked", len(mk), "max S_f ~", len(mk) / max(1, 0.1 * len(t)), "days", day(min(r["ts"] for r in rows)), day(max(r["ts"] for r in rows)))
pos = collections.Counter()
for r in allr:
    if r["cls"] == "approval_timeout": pos[day(r["ts"])] += 1
print("approval_timeout per day (toolfail_rows)", sorted(pos.items()))
pos = collections.Counter()
for r in fresh:
    if r["cls"] == "approval_timeout": pos[day(r["ts"])] += 1
print("approval_timeout per day (fresh)", sorted(pos.items()))
