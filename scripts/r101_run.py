"""r101: kanban preload exposure (see r101_prereg.md). Reads session and user rows only. Usage: python -I -B r101_run.py out.json"""
import collections
import datetime as D
import json
import sqlite3
import sys

H = "/Users/kvn/.hermes/profiles/"
MARK = 'launched this CLI session with the "unattended-no-approval" skill preloaded'
PROFILES = ("tek", "poteto", "pc")


def utc(*a):
    return D.datetime(*a, tzinfo=D.timezone.utc).timestamp()


S, PRE, B = utc(2026, 11, 20), utc(2026, 11, 28), 1795944934.0
E, L6 = utc(2026, 11, 30, 10), utc(2026, 11, 30, 4)
rows = []  # (profile, started, marked, has_user_row, seconds from start to first marker row)
for p in PROFILES:
    c = sqlite3.connect("file:%s%s/state.db?mode=ro" % (H, p), uri=True)
    marked = dict(c.execute(
        "select m.session_id, min(m.timestamp) from messages m join sessions s on s.id=m.session_id "
        "where s.source='kanban' and s.started_at>=? and m.role='user' and instr(m.content,?)>0 group by 1", (S, MARK)))
    q = ("select s.id, s.started_at, exists(select 1 from messages m where m.session_id=s.id and m.role='user') "
         "from sessions s where s.source='kanban' and s.started_at>=? and s.started_at<?")
    for sid, st, has_user in c.execute(q, (S, E)):
        rows.append((p, st, sid in marked, bool(has_user), marked[sid] - st if sid in marked else None))


def share(lo, hi, p=None):
    x = [r for r in rows if lo <= r[1] < hi and p in (None, r[0])]
    k = sum(r[2] for r in x)
    return {"n": len(x), "marked": k, "share": round(k / len(x), 4) if x else None,
            "no_user_row": sum(not r[3] for r in x)}


out = {}
for name, lo, hi in (("PRE", PRE, B), ("POST", B, E), ("LAST6", L6, E)):
    out[name] = share(lo, hi)
    out[name]["by_profile"] = {p: share(lo, hi, p) for p in PROFILES}
day = collections.defaultdict(lambda: [0, 0])
for p, st, m, *_ in rows:
    d = D.datetime.fromtimestamp(st, D.timezone.utc).strftime("%m-%d")
    day[d, p][0] += m
    day[d, p][1] += 1
out["daily_marked_total"] = {"%s %s" % k: v for k, v in sorted(day.items())}
first = {p: [r[1] for r in rows if r[2] and r[0] == p] for p in PROFILES}
out["first_marked_session_start"] = {p: D.datetime.fromtimestamp(min(v), D.timezone.utc).isoformat()
                                     for p, v in first.items() if v}
out["marked_first_row_over_60s_after_start"] = sum(r[4] > 60 for r in rows if r[2])
a, b = out["PRE"], out["POST"]
verdict = "INCONCLUSIVE"
if a["n"] >= 20 and b["n"] >= 20:
    d = b["share"] - a["share"]
    out["diff_post_pre"] = round(d, 4)
    if d >= 0.5 and (out["LAST6"]["share"] or 0) >= 0.5:
        verdict = "KEEP"
    elif d < 0.1:
        verdict = "DROP"
out["verdict"] = verdict
print(json.dumps(out, indent=1))
with open(sys.argv[1], "w") as f:
    json.dump(out, f, indent=1)
