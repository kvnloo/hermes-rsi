"""r25 data+gate. Usage: python -I r25_data.py gate | python -I r25_data.py run out.json  (gate prints counts only)"""
import sqlite3, json, sys, re, datetime, random, collections, time
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
H = "/Users/kvn/.hermes/profiles/"
T0 = datetime.datetime(2026, 11, 20, tzinfo=datetime.UTC).timestamp()
END = time.time() - 3600
DENY = re.compile(r"cron jobs run without a user|single-query mode|no approval channel|this session runs without|unattended", re.I)
PY = re.compile(r"python3?\b[^|;&]*\s-I?B?c\b|python3?\s+-[A-Za-z]*c\s")
HD = re.compile(r"<<-?\s*[\"'A-Za-z_]")
SF = re.compile(r"\b(python3?|bash|sh|node)\b(\s+-[A-Za-z]+)*\s+\S+\.(py|sh|js)\b")


def shape(cmd):
    if PY.search(cmd):
        return "pyc"
    if HD.search(cmd):
        return "heredoc"
    if SF.search(cmd):
        return "sfile"
    return "other"


mode = sys.argv[1]
rows = []
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect("file:%s%s/state.db?mode=ro" % (H, p), uri=True)
    src = {r[0]: r[1] for r in c.execute("select id,source from sessions")}
    calls = {}
    for mid, sid, ts, tcs in c.execute("select id,session_id,timestamp,tool_calls from messages where role='assistant' and tool_calls is not null and active=1 and timestamp>? and timestamp<=? order by id", (T0, END)):
        if src.get(sid) not in ("kanban", "subagent"):
            continue
        try:
            for i, tc in enumerate(json.loads(tcs)):
                f = tc.get("function", {})
                if f.get("name") != "terminal":
                    continue
                try:
                    cmd = json.loads(f.get("arguments") or "{}").get("command", "")
                except Exception:
                    cmd = f.get("arguments") or ""
                calls[tc.get("id") or tc.get("call_id")] = (sid, mid, i, cmd or "")
        except Exception:
            pass
    for tcid, content in c.execute("select tool_call_id,content from messages where role='tool' and tool_call_id is not null and active=1 and timestamp>?", (T0,)):
        if tcid in calls:
            sid, mid, i, cmd = calls[tcid]
            cl = T.classify(content)
            ct = content or ""
            if cl == "approval_timeout":
                o = "timeout"
            elif cl is not None and "BLOCKED" in ct[:300] and DENY.search(ct[:600]):
                o = "deny"
            else:
                o = "ok"
            rows.append(dict(p=p, sid=sid, mid=mid, i=i, src=src[sid], o=o, sh=shape(cmd), cmd=cmd[:300]))
rows.sort(key=lambda r: (r["p"], r["sid"], r["mid"], r["i"]))
first = {}
for r in rows:
    first.setdefault((r["p"], r["sid"], r["sh"]), r)
F = list(first.values())
cnt = collections.Counter((r["src"], r["sh"], r["o"]) for r in F)
if mode == "gate":
    for s in ("kanban", "subagent"):
        t = sum(cnt[(s, sh, "timeout")] for sh in ("pyc", "heredoc"))
        n = sum(v for (ss, sh, o), v in cnt.items() if ss == s and sh == "sfile")
        print(s, "first-in-session pyc+heredoc timeouts", t, "sfile first calls", n, "GATE", "PASS" if t >= 30 and n >= 100 else "FAIL")
    print(sorted(cnt.items()))
    sys.exit()
random.seed(25)
out = {}
for s in ("kanban", "subagent"):
    sub = [r for r in F if r["src"] == s and r["sh"] != "other"]
    sess = collections.defaultdict(list)
    for r in sub:
        sess[(r["p"], r["sid"])].append(r)
    keys = list(sess)

    def rate(rs, shs, o):
        x = [r for r in rs if r["sh"] in shs]
        return (sum(r["o"] == o for r in x) / len(x)) if x else float("nan")

    def stat(ks, o, a):
        rs = [r for k in ks for r in sess[k]]
        return rate(rs, a, o) - rate(rs, ("sfile",), o)

    res = {}
    for o in ("timeout", "deny"):
        for name, a in (("pyc+hd", ("pyc", "heredoc")), ("pyc", ("pyc",)), ("heredoc", ("heredoc",))):
            pt = stat(keys, o, a)
            bs = sorted(b for b in (stat([random.choice(keys) for _ in keys], o, a) for _ in range(2000)) if b == b)
            res["%s:%s-sfile" % (o, name)] = [round(pt, 4), round(bs[50], 4), round(bs[1949], 4)] if bs else None
    res["rates_n"] = {sh: [sum(1 for r in sub if r["sh"] == sh), {o: round(rate(sub, (sh,), o), 4) for o in ("timeout", "deny")}] for sh in ("pyc", "heredoc", "sfile")}
    out[s] = res
print(json.dumps(out, indent=1))
json.dump(out, open(sys.argv[2], "w"), indent=1)
