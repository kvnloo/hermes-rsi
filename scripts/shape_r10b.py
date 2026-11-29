"""r10 post hoc (labelled): exclusive breakdown, 3-way outcome per shape x source, hours, per-day. Usage: python -I shape_r10b.py"""
import sqlite3, json, collections, sys, re, datetime
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
H = "/Users/kvn/.hermes/profiles/"
T0 = datetime.datetime(2026, 11, 20, tzinfo=datetime.UTC).timestamp()
CUT = datetime.datetime(2026, 11, 28, tzinfo=datetime.UTC).timestamp()
D29 = datetime.datetime(2026, 11, 29, tzinfo=datetime.UTC).timestamp()
DENY = re.compile(r"cron jobs run without a user|single-query mode|no approval channel|this session runs without|unattended", re.I)
RX = {"pycmd": re.compile(r"python3?\b[^|;&]*\s-I?B?c\b|python3?\s+-[A-Za-z]*c\s"), "heredoc": re.compile(r"<<-?\s*['\"]?\w+"),
      "cp_mv_rm": re.compile(r"\b(cp|mv|rm|ln|chmod|chown|mkdir)\b"), "ssh": re.compile(r"\bssh\b|\bscp\b|\brsync\b")}
rows = []
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect("file:%s%s/state.db?mode=ro" % (H, p), uri=True)
    src = {r[0]: r[1] for r in c.execute("select id,source from sessions")}
    calls = {}
    for sid, ts, tcs in c.execute("select session_id,timestamp,tool_calls from messages where role='assistant' and tool_calls is not null and active=1 and timestamp>?", (T0,)):
        if src.get(sid) not in ("kanban", "subagent"):
            continue
        try:
            for tc in json.loads(tcs):
                f = tc.get("function", {})
                if f.get("name") != "terminal":
                    continue
                try:
                    cmd = json.loads(f.get("arguments") or "{}").get("command", "")
                except Exception:
                    cmd = f.get("arguments") or ""
                calls[tc.get("id") or tc.get("call_id")] = (sid, ts, cmd)
        except Exception:
            pass
    for tcid, ts2, content in c.execute("select tool_call_id,timestamp,content from messages where role='tool' and tool_call_id is not null and active=1 and timestamp>?", (T0,)):
        if tcid in calls:
            sid, ts, cmd = calls[tcid]
            cl = T.classify(content)
            o = "timeout" if cl == "approval_timeout" else ("deny" if cl is not None and "BLOCKED" in (content or "")[:300] and DENY.search((content or "")[:600]) else "other")
            rows.append(dict(src=src[sid], ts=ts, wait=ts2 - ts, o=o, sh=frozenset(k for k, r in RX.items() if r.search(cmd or "")), cmd=cmd))
te = [r for r in rows if r["ts"] >= CUT]
to = [r for r in te if r["o"] == "timeout"]
print("test timeouts", len(to), "hours", round(sum(r["wait"] for r in to) / 3600, 2))
ex = collections.Counter()
hrs = collections.Counter()
for r in to:
    k = "+".join(sorted(r["sh"] & {"pycmd", "heredoc", "cp_mv_rm"})) or "none"
    ex[k] += 1
    hrs[k] += r["wait"] / 3600
print("exclusive among TOP3 shapes (timeouts):", [(k, v, round(hrs[k], 2)) for k, v in ex.most_common()])
for d, lo, hi in (("11-28", CUT, D29), ("11-29", D29, 9e12)):
    x = [r for r in te if lo <= r["ts"] < hi]
    t = [r for r in x if r["o"] == "timeout"]
    f = [r for r in x if r["sh"] & {"pycmd", "heredoc", "cp_mv_rm"}]
    ft = [r for r in f if r["o"] == "timeout"]
    print(d, "calls", len(x), "timeouts", len(t), "TOP3 cov", round(len(ft) / max(1, len(t)), 3), "prec", round(len(ft) / max(1, len(f)), 4), "pycmd cov", round(sum(1 for r in t if "pycmd" in r["sh"]) / max(1, len(t)), 3))
print("3-way outcome by shape x source, all days 11-20+ (pass/other, deny, timeout):")
for sh in ("pycmd", "heredoc", "cp_mv_rm", "ssh", "ANY"):
    for s in ("kanban", "subagent"):
        x = [r for r in rows if r["src"] == s and (sh == "ANY" or sh in r["sh"])]
        c = collections.Counter(r["o"] for r in x)
        print(sh, s, len(x), dict(c))
print("test only pycmd:")
for s in ("kanban", "subagent"):
    x = [r for r in te if r["src"] == s and "pycmd" in r["sh"]]
    print(s, len(x), dict(collections.Counter(r["o"] for r in x)))
print("misses (timeouts with no TOP3 shape), first 12 commands:")
for r in [r for r in to if not (r["sh"] & {"pycmd", "heredoc", "cp_mv_rm"})][:12]:
    print(" ", r["src"], (r["cmd"] or "")[:110].replace("\n", " "))
