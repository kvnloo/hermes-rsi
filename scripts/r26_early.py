"""POST HOC fixes (sysprompt carry, assistant-first ref, other-session placebo, active window only). Round 26 (early half): re-fetch risk of r22 batch-20 stale clear. prereg: r25_prereg.md. usage: r25_refetch.py [maxsessions]"""
import sqlite3, json, collections, sys, re, random
import numpy as np

LIM = int(sys.argv[1]) if len(sys.argv) > 1 else 10**9
T0, K, S, M = 1795336911.917302, 20, 2000, 20
TOK = re.compile(r"[A-Za-z0-9_./\-]{8,80}")
OUT = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r26_early.json"
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
sess = db.execute("select s.id,s.source,s.api_call_count,s.started_at,coalesce(length(p.prompt),0) from sessions s left join system_prompts p on p.hash=s.system_prompt_hash "
                  "where s.started_at>=? and s.api_call_count>0 and s.model='claude-opus-5-5'", (T0,)).fetchall()
SPLIT = float(np.median([r[3] for r in sess]))
sess = [r for r in sess if r[3] < SPLIT][:LIM]


def toks(t):
    return {x for x in TOK.findall(t[:200000]) if any(c.isdigit() or c in "/_." for c in x)}


def windows(items):
    # item = (role, content, tool_calls, active, summary)
    wins, cur = [], []
    for m in (x for x in items if x[3] == 0):
        if m[4] == 1 and cur:
            wins.append(cur)
            cur = []
        cur.append(m)
    if cur:
        wins.append(cur)
    act = [x for x in items if x[3] == 1]
    if act:
        wins.append(act)
    return wins


rows, corpora = [], []
for sid, src, nc, st, sysl in sess:
    ms = db.execute("select role,coalesce(api_content,content,''),coalesce(tool_calls,''),active,_compressed_summary "
                    "from messages where session_id=? order by id", (sid,)).fetchall()
    if not ms:
        continue
    wins = windows(ms)
    n_tot = sum(sum(1 for m in w if m[0] == "assistant") for w in wins)
    if abs(n_tot - nc) > 0.2 * nc:
        continue
    R = dict(sid=sid, src=src, carry=0.0, gross=0.0, refetch=0.0, ncl=0, nref=0, cl_sz=0.0, ref_sz=0.0,
             ny=0, nyref=0, ph=0, nph=0, pl=[])
    for w in wins[-1:]:
        n = sum(1 for m in w if m[0] == "assistant")
        if n == 0:
            continue
        k = 0
        res, asst_call = [], {}
        for i, m in enumerate(w):
            if m[0] == "assistant":
                k += 1
                asst_call[i] = k
                R["carry"] += (len(m[1]) + len(m[2])) * (n - k)
            else:
                if m[0] == "tool":
                    res.append((i, k + 1, len(m[1])))
                R["carry"] += len(m[1]) * max(n - k, 0)
        R["carry"] += sysl * n
        big = [(i, a, s) for i, a, s in res if s >= S and a <= n]
        if not big:
            continue
        tk = [toks(m[1] + " " + m[2]) for m in w]
        idx = collections.defaultdict(set)
        for i, ts in enumerate(tk):
            for x in ts:
                idx[x].add(i)
        corpora.append((sid, set().union(*[tk[i] for i in asst_call if asst_call[i] > 0])))
        call_msg = {kk: j for j, kk in asst_call.items()}
        for i, a, s in big:
            # young control: tokens absent from all earlier messages; referenced by an assistant call in [a, a+K)
            dy = [x for x in tk[i] if min(idx[x]) == i]
            R["ny"] += 1
            if any(j in asst_call and a <= asst_call[j] < a + K for x in dy for j in idx[x] if j > i):
                R["nyref"] += 1
            c = ((a + K + M - 1) // M) * M  # first batch call with age >= K
            if c > n:
                continue
            R["gross"] += s * (n - c + 1)
            R["ncl"] += 1
            R["cl_sz"] += s
            cm = call_msg[c]
            # distinctive: every occurrence is the result itself or at/after the clear point
            dist = [x for x in tk[i] if all(j == i or j >= cm for j in idx[x])]
            refs = []
            for x in dist:
                post = sorted(j for j in idx[x] if j >= cm)
                if post and post[0] in asst_call:
                    refs.append(asst_call[post[0]])
            if refs:
                R["nref"] += 1
                R["ref_sz"] += s
                R["refetch"] += s * (n - min(refs) + 1)
            R["pl"].append(set(dist))
    if R["ncl"] or R["ny"]:
        rows.append(R)
print("sessions", len(rows), file=sys.stderr)
random.seed(0)
for R in rows:
    for ds in R.pop("pl"):
        R["nph"] += 1
        o = random.choice(corpora)
        while o[0] == R["sid"]:
            o = random.choice(corpora)
        R["ph"] += bool(ds & o[1])


def tot(L, k):
    return sum(r[k] for r in L)


def ratio(L, a, b):
    return tot(L, a) / tot(L, b) if tot(L, b) else float("nan")


def boot(L, a, b, B=2000):
    rng = np.random.default_rng(0)
    A = np.array([r[a] for r in L], float)
    D = np.array([r[b] for r in L], float)
    o = []
    for _ in range(B):
        i = rng.integers(0, len(L), len(L))
        d = D[i].sum()
        o.append(A[i].sum() / d if d else np.nan)
    return np.nanpercentile(o, [2.5, 97.5]).tolist()


res = dict(n_sessions=len(rows), gross_share_of_carry=ratio(rows, "gross", "carry"), gross_ci=boot(rows, "gross", "carry"),
           refetch_over_gross=ratio(rows, "refetch", "gross"), refetch_ci=boot(rows, "refetch", "gross"),
           net_share_of_carry=(tot(rows, "gross") - tot(rows, "refetch")) / tot(rows, "carry"),
           cleared=tot(rows, "ncl"), referenced=tot(rows, "nref"), ref_rate=ratio(rows, "nref", "ncl"),
           ref_size_share=ratio(rows, "ref_sz", "cl_sz"), placebo_rate=ratio(rows, "ph", "nph"),
           young_rate=ratio(rows, "nyref", "ny"), n_young=tot(rows, "ny"))
print(json.dumps(res, indent=1))
json.dump(res, open(OUT, "w"), indent=1)
