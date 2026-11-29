"""Round 33: patch/execute_code retry streaks (r16 copy). usage: r16_retry.py early|late [audit]"""
import sqlite3, json, collections, sys, re, random
import numpy as np

HALF = sys.argv[1]
AUDIT = len(sys.argv) > 2
T0 = 1795336911.917302
import os
JT = float(sys.argv[3]) if len(sys.argv) > 3 else 0.8
os.environ["SUF"] = "" if JT == 0.8 else "_jt%s" % sys.argv[3]  # retry similarity threshold (sensitivity knob; prereg value 0.8)
OUT = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r33_%s%s.json" % (HALF, os.environ.get("SUF", ""))
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
sess = db.execute(
    "select s.id, s.source, s.api_call_count, s.started_at, coalesce(length(p.prompt),0) from sessions s "
    "left join system_prompts p on p.hash=s.system_prompt_hash "
    "where s.started_at>=? and s.api_call_count>0 and s.model='claude-opus-5-5'", (T0,)).fetchall()
SPLIT = float(np.median([r[3] for r in sess]))
sess = [r for r in sess if (r[3] < SPLIT) == (HALF == "early")]
S = {r[0]: r for r in sess}
msgs = collections.defaultdict(list)
q = ("select m.session_id, m.role, coalesce(length(coalesce(m.api_content,m.content)),0), coalesce(length(m.tool_calls),0), "
     "coalesce(m.tool_name,''), m.active, m._compressed_summary, m.tool_calls, "
     "case when m.role='tool' then substr(m.content,1,100000) end "
     "from messages m join sessions s on s.id=m.session_id where s.started_at>=? and s.model='claude-opus-5-5' "
     "order by m.session_id, m.id")
for r in db.execute(q, (T0,)):
    if r[0] in S:
        msgs[r[0]].append(r[1:])

BENIGN = re.compile(r"^\s*(?:cd [^;&|]*&&\s*)?(grep|egrep|rg|diff|cmp|test|\[|ls|git diff|pgrep|which|command -v)\b")
BAD = re.compile(r"Traceback \(most recent|command not found|No such file or directory|Permission denied|ModuleNotFoundError|SyntaxError", re.I)


def norm(c):
    return set(re.sub(r"[0-9a-f]{7,}|\d+", "#", c).split())


def jac(a, b):
    return len(a & b) / max(len(a | b), 1)


def failed(cmd, res, tool=None):
    try:
        j = json.loads(res)
        if tool == "patch":
            return isinstance(j, dict) and ("error" in j or j.get("success") is False)
        if tool == "execute_code":
            return isinstance(j, dict) and j.get("status") == "error"
    except Exception:
        return False
    if not isinstance(j, dict) or BENIGN.match(cmd):
        return False
    ec = j.get("exit_code")
    if ec not in (0, None):
        return True
    return bool(BAD.search(str(j.get("output", ""))[-600:]))


def windows(items):
    wins, cur = [], []
    for m in (x for x in items if x[4] == 0):
        if m[5] == 1 and cur:
            wins.append(cur)
            cur = []
        cur.append(m)
    if cur:
        wins.append(cur)
    act = [x for x in items if x[4] == 1]
    if act:
        wins.append(act)
    return wins


def cmds_of(tcj):
    out = []
    try:
        for tc in json.loads(tcj or "[]"):
            a = json.loads(tc["function"]["arguments"] or "{}")
            out.append(" ".join(str(v) for v in a.values()) if isinstance(a, dict) else "")
    except Exception:
        out.append("")
    return out


rows, skipped, streak_log = [], collections.Counter(), []
NF = collections.Counter()
for sid, r in S.items():
    ms = msgs.get(sid, [])
    if not ms:
        skipped["no_msgs"] += 1
        continue
    comp = any(m[4] == 0 for m in ms)
    ncall, tot = 0, 0
    sv = {2: 0, 3: 0}
    nsv = {2: 0, 3: 0}
    for w in windows(ms):
        order = []
        for m in w:
            if m[0] == "assistant":
                order += cmds_of(m[6])
        ctx, ti, k, callctx, seq = r[4], 0, -1, [], []
        for role, clen, tclen, tool, act, summ, tcj, res in w:
            if role == "assistant":
                k += 1
                callctx.append(ctx)
                ctx += clen + tclen
            elif role == "tool":
                ctx += clen
                cmd = order[ti] if ti < len(order) else ""
                ti += 1
                seq.append((k, tool, cmd, res))
            else:
                ctx += clen
        ncall += k + 1
        tot += sum(callctx)
        cur = []

        def close():
            global cur
            for K in (2, 3):
                for ci2, _, _ in cur[K:]:
                    sv[K] += callctx[ci2 + 1] if ci2 + 1 < len(callctx) else callctx[ci2]
                    nsv[K] += 1
            if len(cur) >= 2:
                streak_log.append(dict(sid=sid, src=r[1], n=len(cur), cmds=[c[2][:160] for c in cur[:4]]))
            cur = []

        for ci2, tool, cmd, res in seq:
            if tool in ("patch", "execute_code"):
                NF[tool] += 1
                if failed(cmd, res or "", tool):
                    NF['failed'] += 1
                    n = norm(cmd)
                    if cur and jac(cur[-1][1], n) >= JT:
                        cur.append((ci2, n, cmd))
                    else:
                        close()
                        cur = [(ci2, n, cmd)]
                else:
                    close()
            elif tool == "write_file":
                close()
        close()
    if abs(ncall - r[2]) > 0.2 * r[2]:
        skipped["mismatch"] += 1
        continue
    rows.append(dict(sid=sid, src=r[1], comp=comp, calls=ncall, tot=tot, sv2=sv[2], sv3=sv[3], n2=nsv[2], n3=nsv[3]))


def agg(L, key):
    return sum(x[key] for x in L) / sum(x["tot"] for x in L)


rng = np.random.default_rng(0)


def boot(L, key, B=2000):
    t = np.array([x["tot"] for x in L], float)
    v = np.array([x[key] for x in L], float)
    o = []
    for _ in range(B):
        i = rng.integers(0, len(L), len(L))
        o.append(v[i].sum() / t[i].sum())
    return np.percentile(o, [2.5, 97.5]).tolist()


res = dict(half=HALF, n_framed=len(sess), n_used=len(rows), skipped=dict(skipped))
for key in ("sv3", "sv2"):
    res[key] = dict(share=agg(rows, key), ci=boot(rows, key))
tc = sum(x["calls"] for x in rows)
res["calls_saveable"] = dict(k3=sum(x["n3"] for x in rows) / tc, k2=sum(x["n2"] for x in rows) / tc)
res["by_src"] = {s: dict(n=len([x for x in rows if x["src"] == s]), sv3=agg([x for x in rows if x["src"] == s], "sv3"))
                 for s in sorted({x["src"] for x in rows})}
srt = sorted(rows, key=lambda x: -x["sv3"])
tt = sum(x["sv3"] for x in rows) or 1
res["top1_share_of_sv3"] = srt[0]["sv3"] / tt
res["top5_share_of_sv3"] = sum(x["sv3"] for x in srt[:5]) / tt
res["sessions_with_streak3"] = sum(1 for x in rows if x["n3"] > 0)
res["fail_counts"] = dict(NF)
res["streak_len_hist"] = dict(collections.Counter(min(s["n"], 8) for s in streak_log))
print(json.dumps(res, indent=1))
json.dump(res, open(OUT, "w"), indent=1)
if AUDIT:
    random.seed(1)
    L = [s for s in streak_log if s["n"] >= 3]
    for s in random.sample(L, min(30, len(L))):
        print("----", s["sid"][:12], s["src"], "len", s["n"])
        for c in s["cmds"]:
            print("   ", c.replace("\n", " ")[:150])
