"""r22: dropped-turn proxy. Prereg in r22_prereg.md (commit c0024c9). Read-only on state.db."""
import sqlite3, json, random, sys, datetime
from collections import defaultdict
HOME = "/Users/kvn/.hermes/profiles/"
SRC = ("gui", "tui", "local", "acp", "api_server", "desktop")
T0 = datetime.datetime(2026, 11, 20, tzinfo=datetime.timezone.utc).timestamp()
SPLIT = datetime.datetime(2026, 11, 26, tzinfo=datetime.timezone.utc).timestamp()
ev = []  # (profile, session, kind A/B, ping, gap, ts, uid)
for prof in ("tek", "poteto", "pc"):
    db = sqlite3.connect(f"file:{HOME}{prof}/state.db?mode=ro", uri=True)
    sess = [r[0] for r in db.execute(
        f"select id from sessions where started_at>=? and source in ({','.join('?'*len(SRC))})", (T0,) + SRC)]
    for sid in sess:
        prev = None
        for mid, role, content, tc, fr, ts in db.execute(
                "select id,role,content,tool_calls,finish_reason,timestamp from messages where session_id=? order by id", (sid,)):
            if role == "user" and prev is not None and prev[0] == "assistant":
                _, plen, ptc, pfr, pts = prev
                if not ptc and pfr != "tool_calls":  # literal prereg (r22 v1 had `and plen > 0`, a deviation)
                    kind = "A" if plen <= 300 else "B"
                    c = (content or "").strip()
                    gap = ts - pts
                    ping = int(len(c) <= 8 and "?" in c and gap >= 120)
                    ev.append((prof, sid, kind, ping, gap, ts, mid, plen))
            if role in ("user", "assistant"):
                prev = (role, len(content or ""), bool(tc), fr, ts) if role == "assistant" else None
            elif role == "tool":
                prev = None
random.seed(0)
def rate(rows):
    return sum(r[3] for r in rows) / len(rows) if rows else float("nan")
def lift(rows):
    a = [r for r in rows if r[2] == "A"]; b = [r for r in rows if r[2] == "B"]
    return rate(a) / rate(b) if b and rate(b) > 0 else float("nan")
out = {}
for name, rows in (("all", ev), ("train", [r for r in ev if r[5] < SPLIT]), ("test", [r for r in ev if r[5] >= SPLIT])):
    a = [r for r in rows if r[2] == "A"]; b = [r for r in rows if r[2] == "B"]
    bys = defaultdict(list)
    for r in rows: bys[r[1]].append(r)
    keys = list(bys); ls = []
    for _ in range(1000):
        s = [x for k in random.choices(keys, k=len(keys)) for x in bys[k]]
        l = lift(s)
        if l == l: ls.append(l)
    ls.sort()
    out[name] = dict(nA=len(a), nB=len(b), pingA=sum(r[3] for r in a), pingB=sum(r[3] for r in b),
                     rateA=rate(a), rateB=rate(b), lift=lift(rows),
                     ci=(ls[int(.025*len(ls))], ls[int(.975*len(ls))]) if ls else None,
                     gap_hours_pingA=sum(r[4] for r in a if r[3]) / 3600, gap_hours_pingB=sum(r[4] for r in b if r[3]) / 3600,
                     sessions=len(keys))
ctrl = [r for r in ev if r[1] and r[6] == 302631]
out["G1_control"] = [list(c) for c in ctrl]
out["A_ping_nonempty_deviation"] = sum(1 for r in ev if r[2] == "A" and r[3] and r[7] > 0)
out["A_ping_empty"] = sum(1 for r in ev if r[2] == "A" and r[3] and r[7] == 0)
out["by_profile_pingA"] = {p: sum(1 for r in ev if r[0] == p and r[2] == "A" and r[3]) for p in ("tek", "poteto", "pc")}
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r22_out.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
