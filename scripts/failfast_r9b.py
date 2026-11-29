"""Round 9: does an immediate approval deny (fail-fast) cost the session its recovery vs a timed-out approval?
PRE-REGISTERED (written before any outcome was computed; the probe only counted sessions/prefixes per day).
Hypothesis: sessions whose approval-gated call was DENIED AT ONCE recover (a later non-failing tool call within 30 min of the result)
at a rate >= the timed-out arm minus 0.10, while waiting ~0 instead of ~10 min. If so P3 (fail-fast) does not cost recovery.
Unit: first approval-class event per (profile, session), window 11-20..now. Events:
  TIMEOUT = classify == approval_timeout; DENY = classified failure whose text has BLOCKED and
  (cron jobs run without a user|single-query mode|no approval channel|this session runs without|unattended).
Primary contrast: within sources subagent+kanban, DENY vs TIMEOUT (same source, so source is held fixed). Secondary: cron DENY (never timed out).
Metric R = share of events with a later tool row in the same session within 30 min of the event result whose class is None (non-failing).
Also: median wait (result ts - call ts).
Rule: supports fail-fast (KEEP) if R_deny - R_timeout >= -0.10 with bootstrap lower CI >= -0.15; DROP if CI upper < -0.10; else INCONCLUSIVE.
Confound: command type differs between arms; observational, not the harness split.
Usage: python -I failfast_r9.py <out.json>"""
import collections, json, random, re, sqlite3, sys, datetime, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import toolfail as T
H = Path.home() / ".hermes/profiles"
DENY = re.compile(r"cron jobs run without a user|single-query mode|no approval channel|this session runs without|unattended", re.I)
T0 = datetime.datetime(2026, 11, 20, tzinfo=datetime.UTC).timestamp()
events = []
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{H / p / 'state.db'}?mode=ro", uri=True)
    src = {s: so for s, so in c.execute("select id, source from sessions")}
    calls = {}
    for sid, ts, tcs in c.execute("select session_id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                calls[tc.get("id") or tc.get("call_id")] = (sid, ts)
        except Exception:
            pass
    rows = collections.defaultdict(list)
    for tcid, sid, ts, content in c.execute("select tool_call_id, session_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1 and timestamp>?", (T0,)):
        if tcid in calls:
            rows[sid].append((ts, T.classify(content), content or "", tcid))
    for sid, rs in rows.items():
        rs.sort(key=lambda r: r[0])
        for i, (ts, cl, content, tcid) in enumerate(rs):
            kind = None
            if cl == "approval_timeout":
                kind = "TIMEOUT"
            elif cl is not None and "BLOCKED" in content[:300] and DENY.search(content[:600]):
                kind = "DENY"
            if not kind:
                continue
            cts = calls[tcid][1]
            rec = any(r[1] is None and ts < calls[r[3]][1] and r[0] - ts <= 1800 for r in rs[i + 1:])  # POST HOC: call issued after the event result
            cens = ts > time.time() - 1800  # POST HOC: <30 min of data window left after the event (not session end)
            events.append(dict(p=p, sid=sid, src=src.get(sid, "?"), kind=kind, wait=ts - cts, rec=rec, cens=cens, cl=cl,
                               day=datetime.datetime.fromtimestamp(cts, datetime.UTC).strftime("%m-%d"), pre=re.sub(r"\d+", "N", content[:90])))
            break  # first approval-class event per session


def rate(es):
    return sum(e["rec"] for e in es) / len(es) if es else float("nan")


def boot(a, b, n=4000):
    random.seed(9)
    ds = []
    for _ in range(n):
        x = [random.choice(a) for _ in a]
        y = [random.choice(b) for _ in b]
        ds.append(rate(x) - rate(y))
    ds.sort()
    return ds[int(.025 * n)], ds[int(.975 * n)]


def med(es):
    w = sorted(e["wait"] for e in es)
    return round(w[len(w) // 2], 1) if w else None


out = {}
n_all = len(events)
events = [e for e in events if not e["cens"]]
print("POST HOC variant; dropped censored", n_all - len(events), "of", n_all)
for k in ("TIMEOUT", "DENY"):
    for s in ("subagent", "kanban"):
        es = [e for e in events if e["kind"] == k and e["src"] == s]
        print(k, s, "n", len(es), "classes", collections.Counter(e["cl"] for e in es).most_common(3))
        print("   days", sorted(collections.Counter(e["day"] for e in es).items()))
        print("   text", collections.Counter(e["pre"][:70] for e in es).most_common(2))
for name, srcs in (("subagent+kanban", {"subagent", "kanban"}), ("subagent", {"subagent"}), ("kanban", {"kanban"}), ("cron", {"cron"}), ("gui", {"gui"})):
    d = [e for e in events if e["src"] in srcs and e["kind"] == "DENY"]
    t = [e for e in events if e["src"] in srcs and e["kind"] == "TIMEOUT"]
    r = dict(n_deny=len(d), n_timeout=len(t), R_deny=round(rate(d), 3), R_timeout=round(rate(t), 3), wait_deny=med(d), wait_timeout=med(t))
    if d and t:
        r["diff"] = round(rate(d) - rate(t), 3)
        r["ci"] = [round(x, 3) for x in boot(d, t)]
    out[name] = r
    print(name, r)
Path(sys.argv[1]).write_text(json.dumps(out, indent=1))
