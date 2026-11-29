"""r21 post hoc (labelled): hot paths, hot filter off, tek date range and per-source Y."""
import json, os, sqlite3, collections, datetime, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
EDIT = {"patch", "write_file"}
WIN = 72 * 3600


def load(profile):
    s = sqlite3.connect(f"file:{os.path.expanduser('~/.hermes/profiles/' + profile + '/state.db')}?mode=ro&immutable=1")
    src = dict(s.execute("select id, source from sessions"))
    ev, asst, users = [], collections.defaultdict(list), collections.defaultdict(list)
    for sid, role, ts, tc in s.execute("select session_id, role, timestamp, tool_calls from messages where role in ('user','assistant') order by timestamp"):
        if role == "user":
            users[sid].append(ts); continue
        ps = []
        try:
            for c in json.loads(tc or "[]"):
                f = c.get("function", {})
                if f.get("name") in EDIT:
                    p = json.loads(f.get("arguments") or "{}").get("path")
                    if p: ps.append(p)
        except Exception:
            pass
        asst[sid].append((ts, ps))
        ev += [(sid, ts, p) for p in ps]
    newest = s.execute("select max(timestamp) from messages").fetchone()[0]
    return ev, asst, users, newest, src


def ymd(t): return datetime.datetime.fromtimestamp(t, datetime.UTC).strftime("%m-%d")


def run(profile, stops, hotfilter):
    ev, asst, users, newest, src = load(profile)
    ss = collections.defaultdict(set); bp = collections.defaultdict(list)
    for sid, ts, p in ev:
        ss[p].add(sid); bp[p].append((ts, sid))
    hot = {p for p, v in ss.items() if len(v) >= 5} if hotfilter else set()
    out = []
    for sid, ts, arm in stops:
        lh = max([u for u in users[sid] if u <= ts], default=0)
        F = {p for t, ps in asst[sid] if lh < t <= ts for p in ps} - hot
        if not F or ts + WIN > newest: continue
        out.append((arm, src.get(sid, "?"), any(s2 != sid and ts < t <= ts + WIN for p in F for t, s2 in bp[p])))
    return out, ss, newest


d = sqlite3.connect(f"file:/Volumes/sandbox/tek/rsi-lab/work/velocity/data.db?mode=ro")
first = {}
for sid, ts, arm in d.execute("select session_id, ts, arm from decisions where n_changed>0 and evidence_present=0 order by ts"):
    first.setdefault(sid, (sid, ts, arm))
stops = list(first.values())
L = ["# r21 post hoc (labelled post hoc; verdict stays DROP)", ""]
res, ss, newest = run("poteto", stops, True)
L.append("5 hot poteto paths (sessions): " + "; ".join(f"{p} ({len(v)})" for p, v in sorted(ss.items(), key=lambda x: -len(x[1]))[:5]))
for hf in (False,):
    r, _, _ = run("poteto", stops, hf)
    for a in ("control", "treat"):
        x = [t for t in r if t[0] == a]
        L.append(f"hot filter OFF poteto {a}: readable {len(x)}, Y {sum(t[2] for t in x)}")
# tek
ev, asst, users, tnew, src = load("tek")
L.append(f"tek messages ts range: {ymd(min(e[1] for e in ev))}..{ymd(tnew)}; edit-event dates: " + str(sorted(collections.Counter(ymd(e[1]) for e in ev).items())))
tstops = []
for sid, msgs in asst.items():
    us = users[sid]
    for t, ps in msgs:
        if ps:
            lh = max([u for u in us if u <= t], default=0)
            nxt = min([u for u in us if u > t], default=float("inf"))
            tstops.append((sid, max(tt for tt, _ in msgs if lh < tt < nxt), "tek")); break
L.append("tek first-edit-stop dates: " + str(sorted(collections.Counter(ymd(t[1]) for t in tstops).items())))
tr, _, _ = run("tek", tstops, True)
by = collections.defaultdict(lambda: [0, 0])
for _, s, y in tr:
    by[s][0] += 1; by[s][1] += y
L.append("tek readable Y by source (n, Y): " + str({k: (v[0], v[1], round(v[1] / v[0], 3)) for k, v in by.items()}))
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "r21_post.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
