"""Round 10. PRE-REGISTERED before any outcome computed (probe showed: kanban 11-28 burst = 55 events / 53 sessions / ~53 distinct
task titles, so no task key concentrates; unit must be command shape).
Hypothesis: a few command-SHAPE classes (fixed regex list below), chosen on train by lift, capture held-out approval_timeout
events in kanban+subagent sessions at precision >= 2x the held-out base rate (timeouts / all terminal calls of those sources) and
cover >= 40% of held-out timeouts.
Split: train = calls before 2026-11-28 00:00Z, test = 11-28 00:00Z .. 11-29 (partial day incl.; era caveat: 10-min tier).
Selection: shapes with >=8 train timeouts, rank by lift = P(timeout|shape)/P(timeout) on train; take top K=3 (fixed). Fire = any of the K shapes.
Baseline = volume-only: same K shapes' share of test non-timeout calls (coverage by volume). Resample unit = session (bootstrap).
Rule: KEEP if coverage>=0.40 and precision>=2x base with bootstrap lower CI of precision > base; DROP if precision CI upper < 2x base; else INCONCLUSIVE.
Usage: python -I shape_r10.py out.json"""
import sqlite3, json, collections, sys, re, random, datetime
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
H = "/Users/kvn/.hermes/profiles/"
T0 = datetime.datetime(2026, 11, 20, tzinfo=datetime.UTC).timestamp()
CUT = datetime.datetime(2026, 11, 28, tzinfo=datetime.UTC).timestamp()
SHAPES = {
    "ssh": r"\bssh\b|\bscp\b|\brsync\b",
    "pycmd": r"python3?\b[^|;&]*\s-I?B?c\b|python3?\s+-[A-Za-z]*c\s",
    "heredoc": r"<<-?\s*['\"]?\w+",
    "curl": r"\bcurl\b|\bwget\b",
    "sleep": r"\bsleep\s+\d",
    "cp_mv_rm": r"\b(cp|mv|rm|ln|chmod|chown|mkdir)\b",
    "append_home": r">>\s*~|>>\s*/Users|>\s*~/|>\s*/Users",
    "git_write": r"\bgit\s+(push|commit|reset|checkout|rebase|merge|stash|add)\b",
    "systemctl": r"\b(systemctl|launchctl|sudo|diskutil|kill|pkill)\b",
    "timeout_wrap": r"\btimeout\s+\d",
    "pipe_xargs": r"\|\s*(xargs|sh|bash)\b|\$\(|`",
    "cd_chain": r"^\s*cd\s+\S+\s*(&&|;)",
    "node_npm": r"\b(npm|npx|node|pnpm|yarn|cargo|go\s+build|make)\b",
}
RX = {k: re.compile(v) for k, v in SHAPES.items()}
rows = []  # (sid, ts, shapes, timeout)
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
    for tcid, content in c.execute("select tool_call_id,content from messages where role='tool' and tool_call_id is not null and active=1 and timestamp>?", (T0,)):
        if tcid in calls:
            sid, ts, cmd = calls[tcid]
            sh = frozenset(k for k, r in RX.items() if r.search(cmd or ""))
            rows.append((p + sid, ts, sh, T.classify(content) == "approval_timeout"))
tr = [r for r in rows if r[1] < CUT]
te = [r for r in rows if r[1] >= CUT]
base_tr = sum(r[3] for r in tr) / len(tr)
base_te = sum(r[3] for r in te) / len(te)
stats = {}
for k in SHAPES:
    n = [r for r in tr if k in r[2]]
    t = sum(r[3] for r in n)
    stats[k] = dict(n=len(n), t=t, prec=round(t / len(n), 4) if n else None, lift=round(t / len(n) / base_tr, 2) if n else None)
cand = [k for k in SHAPES if stats[k]["t"] >= 8]
top = sorted(cand, key=lambda k: -stats[k]["lift"])[:3]
print("train n", len(tr), "timeouts", sum(r[3] for r in tr), "base", round(base_tr, 4))
print("test n", len(te), "timeouts", sum(r[3] for r in te), "base", round(base_te, 4))
for k in SHAPES:
    print(k, stats[k])
print("TOP3", top)


def fire(r, ks):
    return any(k in r[2] for k in ks)


def metrics(rs, ks):
    f = [r for r in rs if fire(r, ks)]
    pos = [r for r in rs if r[3]]
    hits = sum(r[3] for r in f)
    return (hits / len(pos) if pos else float("nan")), (hits / len(f) if f else float("nan")), len(f), hits, len(pos), (sum(1 for r in rs if not r[3] and fire(r, ks)) / max(1, sum(1 for r in rs if not r[3])))


def boot(rs, ks, n=2000):
    by = collections.defaultdict(list)
    for r in rs:
        by[r[0]].append(r)
    ids = list(by)
    random.seed(10)
    cov, prec = [], []
    for _ in range(n):
        s = [x for i in random.choices(ids, k=len(ids)) for x in by[i]]
        m = metrics(s, ks)
        cov.append(m[0]); prec.append(m[1])
    q = lambda a: [round(sorted(x for x in a if x == x)[int(f * (len(a) - 1))], 3) for f in (.025, .975)]
    return q(cov), q(prec)


out = dict(stats=stats, top=top, base_te=base_te, base_tr=base_tr)
for name, ks in (("TOP3", top), ("pycmd", ["pycmd"]), ("heredoc", ["heredoc"]), ("ssh", ["ssh"])) + tuple((k, [k]) for k in ()):
    m = metrics(te, ks)
    b = boot(te, ks)
    out[name] = dict(cov=round(m[0], 3), prec=round(m[1], 4), fires=m[2], hits=m[3], npos=m[4], volshare_nontimeout=round(m[5], 3), cov_ci=b[0], prec_ci=b[1])
    print(name, out[name])
json.dump(out, open(sys.argv[1], "w"), indent=1)
