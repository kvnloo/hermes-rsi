"""Round 16b (POST HOC permissive bound): 3rd+ near-same terminal command per window, non-adjacent, reset only on write_file/patch/execute_code.
Pairs results to commands by tool_call_id. usage: r16b_repeat.py early|late"""
import sqlite3, json, collections, sys, re
import numpy as np

HALF = sys.argv[1]
T0 = 1795336911.917302
OUT = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r16b_%s.json" % HALF
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
sess = db.execute("select s.id, s.source, s.api_call_count, s.started_at, coalesce(length(p.prompt),0) from sessions s "
                  "left join system_prompts p on p.hash=s.system_prompt_hash "
                  "where s.started_at>=? and s.api_call_count>0 and s.model='claude-opus-5-5'", (T0,)).fetchall()
SPLIT = float(np.median([r[3] for r in sess]))
allsess = sess
sess = [r for r in sess if (r[3] < SPLIT) == (HALF == "early")]
S = {r[0]: r for r in sess}
msgs = collections.defaultdict(list)
q = ("select m.session_id, m.role, coalesce(length(coalesce(m.api_content,m.content)),0), coalesce(length(m.tool_calls),0), "
     "coalesce(m.tool_name,''), m.active, m._compressed_summary, m.tool_calls, m.tool_call_id, "
     "case when m.role='tool' then substr(m.content,1,100000) end "
     "from messages m join sessions s on s.id=m.session_id where s.started_at>=? and s.model='claude-opus-5-5' order by m.session_id, m.id")
for r in db.execute(q, (T0,)):
    if r[0] in S:
        msgs[r[0]].append(r[1:])
BENIGN = re.compile(r"^\s*(?:cd [^;&|]*&&\s*)?(grep|egrep|rg|diff|cmp|test|\[|ls|git diff|pgrep|which|command -v)\b")
BAD = re.compile(r"Traceback \(most recent|command not found|No such file or directory|Permission denied|ModuleNotFoundError|SyntaxError", re.I)
POLL = re.compile(r"status|wait|poll|process|check|sleep|list|tail|watch|health|ps\b|get_|read_state|inbox|queue", re.I)


def norm(c):
    return set(re.sub(r"[0-9a-f]{7,}|\d+", "#", c).split())


def jac(a, b):
    return len(a & b) / max(len(a | b), 1)


def failed(cmd, res):
    try:
        j = json.loads(res)
    except Exception:
        return False
    if not isinstance(j, dict) or BENIGN.match(cmd):
        return False
    return j.get("exit_code") not in (0, None) or bool(BAD.search(str(j.get("output", ""))[-600:]))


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


rows, skipped, pair = [], collections.Counter(), collections.Counter()
for sid, r in S.items():
    ms = msgs.get(sid, [])
    if not ms:
        continue
    ncall, tot = 0, 0
    acc = collections.Counter()
    for w in windows(ms):
        cmap = {}
        for m in w:
            if m[0] == "assistant":
                try:
                    for tc in json.loads(m[6] or "[]"):
                        a = json.loads(tc["function"]["arguments"] or "{}")
                        cmap[tc["id"]] = a.get("command", "") if isinstance(a, dict) else ""
                except Exception:
                    pair["unparseable_tc"] += 1
        ctx, k, callctx, seq = r[4], -1, [], []
        for role, clen, tclen, tool, act, summ, tcj, tcid, res in w:
            if role == "assistant":
                k += 1
                callctx.append(ctx)
                ctx += clen + tclen
            else:
                ctx += clen
                if role == "tool":
                    if tcid in cmap:
                        seq.append((k, tool, cmap[tcid], res))
                    else:
                        pair["unpaired_result"] += 1
        ncall += k + 1
        tot += sum(callctx)
        seen = []
        for ci, tool, cmd, res in seq:
            if tool in ("write_file", "patch", "execute_code"):
                seen = []
            elif tool == "terminal":
                n = norm(cmd)
                nsim = sum(1 for p in seen if jac(p, n) >= 0.8)
                seen.append(n)
                if nsim >= 2:  # 3rd+ near-same
                    wgt = callctx[ci + 1] if ci + 1 < len(callctx) else callctx[ci]
                    f = failed(cmd, res or "")
                    poll = bool(POLL.search(cmd))
                    acc["any"] += wgt
                    acc["any_nopoll"] += 0 if poll else wgt
                    acc["failed"] += wgt if f else 0
                    acc["n_any"] += 1
                    acc["n_any_nopoll"] += 0 if poll else 1
                    acc["n_failed"] += 1 if f else 0
    if abs(ncall - r[2]) > 0.2 * r[2]:
        skipped["mismatch"] += 1
        continue
    rows.append(dict(sid=sid, src=r[1], calls=ncall, tot=tot, **acc))
rng = np.random.default_rng(0)
T = np.array([x["tot"] for x in rows], float)
res = dict(half=HALF, n_used=len(rows), skipped=dict(skipped), pairing=dict(pair))
for key in ("any", "any_nopoll", "failed"):
    v = np.array([x.get(key, 0) for x in rows], float)
    o = [v[i].sum() / T[i].sum() for i in (rng.integers(0, len(rows), len(rows)) for _ in range(2000))]
    res[key] = dict(share=float(v.sum() / T.sum()), ci=np.percentile(o, [2.5, 97.5]).tolist())
tc = sum(x["calls"] for x in rows)
res["call_share"] = {k: sum(x.get("n_" + k, 0) for x in rows) / tc for k in ("any", "any_nopoll", "failed")}
srt = sorted(rows, key=lambda x: -x.get("any_nopoll", 0))
tt = sum(x.get("any_nopoll", 0) for x in rows) or 1
res["top1_share_any_nopoll"] = srt[0].get("any_nopoll", 0) / tt
res["top5_share_any_nopoll"] = sum(x.get("any_nopoll", 0) for x in srt[:5]) / tt
res["by_src_any_nopoll"] = {s: sum(x.get("any_nopoll", 0) for x in rows if x["src"] == s) / sum(x["tot"] for x in rows if x["src"] == s)
                            for s in sorted({x["src"] for x in rows})}
res["skipped_token_share_sessions"] = 1 - len(rows) / len(S)
print(json.dumps(res, indent=1))
json.dump(res, open(OUT, "w"), indent=1)
