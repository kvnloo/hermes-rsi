"""r21: cross-session outcome (prereg results/r21_prereg.md)."""
import json, os, sqlite3, collections, bisect
from scipy.stats import beta

WORK = "/Volumes/sandbox/tek/rsi-lab/work/velocity/data.db"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
EDIT = {"patch", "write_file"}
WIN = 72 * 3600


def cp(k, n):
    if n == 0:
        return (None, None)
    lo = 0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(0.975, k + 1, n - k)
    return round(float(lo), 3), round(float(hi), 3)


def load(profile):
    s = sqlite3.connect(f"file:{os.path.expanduser('~/.hermes/profiles/' + profile + '/state.db')}?mode=ro&immutable=1")
    ev = []  # (session, ts, path)
    asst = collections.defaultdict(list)  # session -> [(ts, has_edit_paths)]
    users = collections.defaultdict(list)
    for sid, role, ts, tc in s.execute("select session_id, role, timestamp, tool_calls from messages where role in ('user','assistant') order by timestamp"):
        if role == "user":
            users[sid].append(ts)
            continue
        ps = []
        if tc:
            try:
                for c in json.loads(tc):
                    f = c.get("function", {})
                    if f.get("name") in EDIT:
                        p = json.loads(f.get("arguments") or "{}").get("path")
                        if p:
                            ps.append(p)
            except Exception:
                pass
        asst[sid].append((ts, ps))
        for p in ps:
            ev.append((sid, ts, p))
    newest = s.execute("select max(timestamp) from messages").fetchone()[0]
    return ev, asst, users, newest


def analyse(profile, stops):
    """stops: list of (sid, stop_ts, arm). Returns per-unit dicts."""
    ev, asst, users, newest = load(profile)
    sess_by_path = collections.defaultdict(set)
    for sid, ts, p in ev:
        sess_by_path[p].add(sid)
    hot = {p for p, ss in sess_by_path.items() if len(ss) >= 5}
    ev_ts = sorted(e[1] for e in ev)
    by_path = collections.defaultdict(list)
    for sid, ts, p in ev:
        by_path[p].append((ts, sid))
    res = []
    for sid, ts, arm in stops:
        lh = max([u for u in users[sid] if u <= ts], default=0)
        F = {p for t, ps in asst[sid] if lh < t <= ts for p in ps} - hot
        cens = ts + WIN > newest
        readable = bool(F) and not cens
        y = any(s2 != sid and ts < t <= ts + WIN for p in F for t, s2 in by_path[p])
        opp = any(s2 != sid for s2 in {e[0] for e in ev if ts < e[1] <= ts + WIN}) if readable else False
        res.append(dict(sid=sid, arm=arm, nF=len(F), censored=cens, readable=readable, y=y, opp=opp))
    return res, len(hot)


def summ(r):
    n = len(r)
    rd = [x for x in r if x["readable"]]
    k = sum(x["y"] for x in rd)
    o = sum(x["opp"] for x in rd)
    return dict(n=n, readable=len(rd), read_ci=cp(len(rd), n), y=k, y_rate=k / len(rd) if rd else None, y_ci=cp(k, len(rd)),
                opp=o, opp_rate=o / len(rd) if rd else None, no_file=sum(x["nF"] == 0 for x in r), censored=sum(x["censored"] for x in r))


# poteto A/B stops: earliest per session
d = sqlite3.connect(f"file:{WORK}?mode=ro")
rows = d.execute("select session_id, ts, arm from decisions where n_changed>0 and evidence_present=0 order by ts").fetchall()
first = {}
for sid, ts, arm in rows:
    first.setdefault(sid, (sid, ts, arm))
stops = list(first.values())
res, nhot = analyse("poteto", stops)
S = {a: summ([x for x in res if x["arm"] == a]) for a in ("control", "treat")}

# tek base rate: earliest edit turn per session, stop = last assistant msg of that turn
ev, asst, users, newest = load("tek")
tstops = []
for sid, msgs in asst.items():
    us = users[sid]
    for t, ps in msgs:
        if ps:
            lh = max([u for u in us if u <= t], default=0)
            nxt = min([u for u in us if u > t], default=float("inf"))
            end = max(tt for tt, _ in msgs if lh < tt < nxt)
            tstops.append((sid, end, "tek"))
            break
tres, nhot_t = analyse("tek", tstops)
T = summ(tres)

L = ["# r21 results (prereg results/r21_prereg.md)", "", f"poteto hot files (>=5 sessions): {nhot}; units (sessions) {len(stops)}"]
for a, v in S.items():
    L.append(f"- {a}: {v}")
ok1 = all(v["readable"] / v["n"] >= 0.9 for v in S.values())
ok2 = all(v["opp_rate"] is not None and v["opp_rate"] >= 0.8 for v in S.values())
c = S["control"]
ok3 = c["y_rate"] is not None and 0.05 < c["y_rate"] < 0.95
L += ["", f"bar1 readable>=0.90 both arms: {ok1}; bar2 opportunity>=0.80 both arms: {ok2}; bar3 control Y in (0.05,0.95): {ok3}",
      "", f"tek base rate (hot files {nhot_t}): {T}"]
open(os.path.join(OUT, "r21_xsession.md"), "w").write("\n".join(L) + "\n")
json.dump(dict(poteto=S, tek=T, poteto_units=res), open(os.path.join(OUT, "r21_xsession.json"), "w"), indent=1, default=str)
print("\n".join(L))
