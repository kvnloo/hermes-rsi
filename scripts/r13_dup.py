"""Round 13 PRE-REGISTERED (rules fixed before any outcome seen; gate counts first).
Hypothesis: whether a kanban/subagent terminal call hits an approval timeout is a function of (source, command text).
Unit: session-level group = (source, UTC day, normalised command) restricted to the r10 shapes pycmd/heredoc/cp_mv_rm.
A session is 'timeout' in a group if any identical call timed out (parallel burst = 1). Event = timeout session with >=1 other
session in the same group. Metric A = pooled share of partner sessions that also timed out (exact-dup pairing).
Baseline B = same events, partners = other sessions same (source, day, shape-set) regardless of text.
Normalisation (fixed): lowercase, hex>=8 -> H, digit runs -> N, whitespace collapsed, quotes dropped. No loosening post hoc.
Gate: test window events >= 30, else INCONCLUSIVE. Test = 11-28.. ; train (<11-28) reported for reference.
KEEP(text-determined) if A>=0.5 and A-B CI lower>0.2; DROP(not text-determined) if A-B CI upper<0.2; else INCONCLUSIVE.
Resample unit = group. state.db has no call duration, so human-approved passes cannot be separated (r8 limit).
Usage: python -I r13_dup.py out.json"""
import sqlite3, json, collections, sys, re, random, datetime
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T
H = "/Users/kvn/.hermes/profiles/"
T0 = datetime.datetime(2026, 11, 20, tzinfo=datetime.UTC).timestamp()
CUT = datetime.datetime(2026, 11, 28, tzinfo=datetime.UTC).timestamp()
SH = {"pycmd": r"python3?\b[^|;&]*\s-I?B?c\b|python3?\s+-[A-Za-z]*c\s", "heredoc": r"<<-?\s*['\"]?\w+", "cp_mv_rm": r"\b(cp|mv|rm|ln|chmod|chown|mkdir)\b"}
RX = {k: re.compile(v) for k, v in SH.items()}


def norm(c):
    c = c.lower()
    c = re.sub(r"[0-9a-f]{8,}", "H", c)
    c = re.sub(r"\d+", "N", c)
    return re.sub(r"\s+", " ", c.replace("'", "").replace('"', "")).strip()


rows = []  # (src, day, ncmd, shapes, sid, ts, timeout)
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
            if not sh:
                continue
            d = datetime.datetime.fromtimestamp(ts, datetime.UTC).strftime("%Y-%m-%d")
            rows.append((src[sid], d, norm(cmd), tuple(sorted(sh)), p + sid, ts, T.classify(content) == "approval_timeout"))


def run(rs):
    ex = collections.defaultdict(dict)
    sg = collections.defaultdict(dict)
    shape_of = {}
    for s, d, n, sh, sid, ts, to in rs:
        ex[(s, d, n)][sid] = ex[(s, d, n)].get(sid, False) or to
        sg[(s, d, sh)][sid] = sg[(s, d, sh)].get(sid, False) or to
        shape_of[(s, d, n)] = sh
    out = []
    for k, m in ex.items():
        if len(m) < 2:
            continue
        T_ = sum(m.values())
        if not T_:
            continue
        gs = sg[(k[0], k[1], shape_of[k])]
        S2, T2 = len(gs), sum(gs.values())
        out.append(dict(key=[k[0], k[1], k[2][:90], shape_of[k]], ev=T_, n=len(m), a_num=T_ * (T_ - 1), a_den=T_ * (len(m) - 1),
                        b_num=T_ * (T2 - 1), b_den=T_ * (S2 - 1)))
    return out


def agg(g):
    an = sum(x["a_num"] for x in g)
    ad = sum(x["a_den"] for x in g)
    bn = sum(x["b_num"] for x in g)
    bd = sum(x["b_den"] for x in g)
    return (an / ad if ad else None), (bn / bd if bd else None)


res = {}
for name, rs in (("train", [r for r in rows if r[5] < CUT]), ("test", [r for r in rows if r[5] >= CUT])):
    g = run(rs)
    A, B = agg(g)
    random.seed(13)
    diffs = []
    for _ in range(2000):
        b = [random.choice(g) for _ in g] if g else []
        a, bb = agg(b) if b else (None, None)
        if a is not None and bb is not None:
            diffs.append(a - bb)
    diffs.sort()
    ci = (diffs[int(.025 * len(diffs))], diffs[int(.975 * len(diffs))]) if diffs else None
    res[name] = dict(calls=len(rs), timeouts=sum(r[6] for r in rs), groups=len(g), events=sum(x["ev"] for x in g),
                     A_exact=A, B_shape=B, diff_ci=ci, top=sorted(g, key=lambda x: -x["ev"])[:8])
    print(name, {k: v for k, v in res[name].items() if k != "top"})
json.dump(res, open(sys.argv[1], "w"), indent=1, default=str)
