import collections, json, sqlite3, sys, time, datetime
sys.dont_write_bytecode = True
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
sys.path.insert(1, "/Users/kvn/.hermes/hermes-agent")
from pathlib import Path
from scipy.stats import fisher_exact
from rsi_sidecar import toolfail as T
from tools.approval_detection import detect_dangerous_command as det

W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
sp = json.load(open(W / "toolfail_split.json"))
now = time.time() - 3600
rows = []
nores = collections.Counter()
ncalls = collections.Counter()
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{Path.home()}/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    src = {s: (so, st) for s, so, st in c.execute("select id,source,started_at from sessions")}
    calls = {}
    for sid, ts, tcs in c.execute("select session_id,timestamp,tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                f = tc.get("function", {})
                if f.get("name") == "terminal" and src.get(sid, ("?",))[0] == "kanban":
                    calls[tc.get("id") or tc.get("call_id")] = (sid, ts, f.get("arguments") or "")
        except Exception:
            pass
    res = {t: x for t, x in c.execute("select tool_call_id,content from messages where role='tool' and active=1 and tool_call_id is not null")}
    for t, (sid, ts, a) in calls.items():
        if ts > now:
            continue
        try:
            cm = json.loads(a).get("command")
        except Exception:
            cm = None
        try:
            d = det(cm) if cm else None
        except Exception:
            d = None
        if not (d and d[0]):
            continue
        win = "OLD" if (src[sid][1] >= sp["cutoff"] and ts <= sp["until"]) else ("NEW" if ts > sp["until"] else "TRAIN")
        ncalls[win] += 1
        if t not in res:
            nores[win] += 1
            continue
        cont = res[t]
        cls = T.classify(cont)
        low = cont.lower()
        if cls:
            b = cls
        elif "denied" in low or "not approved" in low:
            b = "deny_text"
        else:
            b = "unclaimed_err" if T.unknown_sig(cont) else "pass"
        rows.append((win, ts, b, T.unknown_sig(cont) if b == "unclaimed_err" else None, cont[:90] if b == "deny_text" else None))
print("flagged calls", dict(ncalls), "no result", dict(nores))
for w in ("TRAIN", "OLD", "NEW"):
    k = collections.Counter(r[2] for r in rows if r[0] == w)
    print(w, sum(k.values()), dict(k))
print("NEW unclaimed heads", collections.Counter(r[3] for r in rows if r[0] == "NEW" and r[2] == "unclaimed_err").most_common(8))
print("deny heads", collections.Counter(r[4] for r in rows if r[2] == "deny_text").most_common(4))
BURST = ("11-28 20", "11-28 21", "11-28 22", "11-28 23")


def tab(w, ex):
    rs = [r for r in rows if r[0] == w and not (ex and datetime.datetime.utcfromtimestamp(r[1]).strftime("%m-%d %H") in BURST)]
    return sum(r[2] == "approval_timeout" for r in rs), len(rs)


for ex in (False, True):
    (a, n1), (b, n2) = tab("OLD", ex), tab("NEW", ex)
    print("excl burst" if ex else "all", "OLD", a, n1, "NEW", b, n2, "fisher p", fisher_exact([[a, n1 - a], [b, n2 - b]])[1])
day = collections.defaultdict(collections.Counter)
for r in rows:
    day[datetime.datetime.utcfromtimestamp(r[1]).strftime("%m-%d")][r[2]] += 1
for d in sorted(day):
    if d >= "11-20":
        print(d, dict(day[d]))
