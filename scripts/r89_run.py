"""r89: out-of-time replication of r10 TOP3 (see r89_prereg.md). Usage: python -I -B r89_run.py out.json
Code check only (amendment while VOID): python -I -B r89_run.py check.json B END  (known window; never r89_out.json)"""
import sqlite3, json, collections, sys, re, random, time, os
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
H = "/Users/kvn/.hermes/profiles/"
B = 1795944934.0
END = time.time() - 3600
if len(sys.argv) == 4:
    if os.path.basename(sys.argv[1]) == "r89_out.json" or float(sys.argv[3]) > B:
        sys.exit("override is for earlier known windows and another output file only")
    B, END = float(sys.argv[2]), float(sys.argv[3])
if os.path.exists(sys.argv[1]) and json.load(open(sys.argv[1]))["verdict"] != "VOID":
    sys.exit("final result already exists; not rerunning")
DENY = re.compile(r"cron jobs run without a user|single-query mode|no approval channel|this session runs without|unattended", re.I)
RX = {  # verbatim from shape_r10.py
    "pycmd": re.compile(r"python3?\b[^|;&]*\s-I?B?c\b|python3?\s+-[A-Za-z]*c\s"),
    "heredoc": re.compile(r"<<-?\s*['\"]?\w+"),
    "cp_mv_rm": re.compile(r"\b(cp|mv|rm|ln|chmod|chown|mkdir)\b"),
}
rows = []
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect("file:%s%s/state.db?mode=ro" % (H, p), uri=True)
    src = {r[0]: r[1] for r in c.execute("select id,source from sessions")}
    calls = {}
    for sid, ts, tcs in c.execute("select session_id,timestamp,tool_calls from messages where role='assistant' and tool_calls is not null and active=1 and timestamp>? and timestamp<=?", (B, END)):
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
                calls[tc.get("id") or tc.get("call_id")] = (sid, ts, cmd, src[sid])
        except Exception:
            pass
    for tcid, ts2, content in c.execute("select tool_call_id,timestamp,content from messages where role='tool' and tool_call_id is not null and active=1 and timestamp>?", (B,)):
        if tcid in calls:
            sid, ts, cmd, s = calls[tcid]
            rows.append(dict(p=p, id=(p, tcid), sid=p + sid, src=s, cmd=cmd, wait=ts2 - ts, content=content or "",
                             to=T.classify(content) == "approval_timeout"))
by_id = {}
nrows = len(rows)
for r in rows:
    d = bool(not r["to"] and T.classify(r["content"]) is not None and "BLOCKED" in r["content"][:300] and DENY.search(r["content"][:600]))
    u = by_id.setdefault(r["id"], dict(r, deny=False))
    u["to"] = u["to"] or r["to"]
    u["deny"] = u["deny"] or d
rows = list(by_id.values())
to = [r for r in rows if r["to"]]
sess = {r["sid"] for r in to}
out = dict(end=END, result_rows=nrows, calls=len(rows), unique_timeouts=len(to), timeout_sessions=len(sess),
           timeouts_outside_pc=sum(r["p"] != "pc" for r in to))
if len(to) < 30 or len(sess) < 10:
    out["verdict"] = "VOID"
    print(out)
    json.dump(out, open(sys.argv[1], "w"), indent=1)
    sys.exit(0)
for r in rows:
    r["sh"] = {k for k, x in RX.items() if x.search(r["cmd"] or "")}


def metrics(rs, ks):
    f = [r for r in rs if r["sh"] & ks]
    pos = sum(r["to"] for r in rs)
    hits = sum(r["to"] for r in f)
    neg = len(rs) - pos
    return dict(cov=hits / pos if pos else float("nan"), prec=hits / len(f) if f else float("nan"), fires=len(f),
                hits=hits, npos=pos, volshare_nontimeout=(len(f) - hits) / max(1, neg))


def boot(rs, ks, n=2000):
    by = collections.defaultdict(list)
    for r in rs:
        by[r["sid"]].append(r)
    ids = list(by)
    random.seed(10)
    cov, prec = [], []
    for _ in range(n):
        m = metrics([x for i in random.choices(ids, k=len(ids)) for x in by[i]], ks)
        cov.append(m["cov"]); prec.append(m["prec"])
    q = lambda a: (lambda s: [s[int(f * (len(s) - 1))] for f in (.025, .975)])(sorted(x for x in a if x == x))
    return q(cov), q(prec)


base = sum(r["to"] for r in rows) / len(rows)
out["base"] = base
for name, ks in (("TOP3", {"pycmd", "heredoc", "cp_mv_rm"}), ("pycmd", {"pycmd"})):
    m = metrics(rows, ks)
    m["cov_ci"], m["prec_ci"] = boot(rows, ks)
    out[name] = m
m = out["TOP3"]
if m["cov"] >= 0.40 and m["prec"] >= 2 * base and m["prec_ci"][0] > base:
    out["verdict"] = "KEEP"
elif m["prec_ci"][1] < 2 * base:
    out["verdict"] = "DROP"
else:
    out["verdict"] = "INCONCLUSIVE"
bys = collections.Counter(r["sid"] for r in to)
out["max_session_share"] = max(bys.values()) / len(to)
out["by_profile_source"] = {f"{p}/{s}": [sum(1 for r in rows if r["p"] == p and r["src"] == s),
                                         sum(1 for r in to if r["p"] == p and r["src"] == s),
                                         sum(1 for r in to if r["p"] == p and r["src"] == s and r["sh"])]
                            for p in ("tek", "poteto", "pc") for s in ("kanban", "subagent")}
out["scope"] = "pc only" if out["timeouts_outside_pc"] < 10 else "pooled"
out["pycmd_outcomes"] = {k: dict(collections.Counter("timeout" if r["to"] else "deny" if r["deny"] else "other"
                                                     for r in rows if r["src"] == k and "pycmd" in r["sh"]))
                         for k in ("kanban", "subagent")}
out["wait_h"] = sum(r["wait"] for r in to) / 3600
out["wait_h_top3"] = sum(r["wait"] for r in to if r["sh"]) / 3600
print(json.dumps(out, indent=1))
json.dump(out, open(sys.argv[1], "w"), indent=1)
