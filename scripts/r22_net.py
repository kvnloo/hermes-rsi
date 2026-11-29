"""Round 22: stale tool-result carry (age>K calls, size>=S) on the r6 ledger. usage: r22_stale.py early|late"""
import sqlite3, json, collections, sys
import numpy as np

HALF = sys.argv[1]
CAP, CPT, T0 = 8000, 1.96, 1795336911.917302
P2 = {"terminal", "session_search", "kanban_show"}
OUT = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r22net_%s.json" % HALF
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
sess = db.execute(
    "select s.id, s.source, s.api_call_count, coalesce(s.input_tokens,0)+coalesce(s.cache_read_tokens,0)+coalesce(s.cache_write_tokens,0),"
    "s.started_at, coalesce(length(p.prompt),0) from sessions s left join system_prompts p on p.hash=s.system_prompt_hash "
    "where s.started_at>=? and s.api_call_count>0 and s.model='claude-opus-5-5'", (T0,)).fetchall()
SPLIT = float(np.median([r[4] for r in sess]))
sess = [r for r in sess if (r[4] < SPLIT) == (HALF == "early")]
S = {r[0]: r for r in sess}
msgs = collections.defaultdict(list)
for r in db.execute("select m.session_id, m.role, coalesce(length(coalesce(m.api_content,m.content)),0), coalesce(length(m.tool_calls),0), coalesce(m.tool_name,''),"
                    "m.active, m._compressed_summary from messages m join sessions s on s.id=m.session_id "
                    "where s.started_at>=? and s.model='claude-opus-5-5' order by m.session_id, m.id", (T0,)):
    if r[0] in S:
        msgs[r[0]].append(r[1:])


def windows(items):
    """item = (role, clen, tclen, tool, active, summary). Inactive rows split at summary rows; active rows form the final window."""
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


MB, KB, SB, CR, CW = 20, 20, 2000, 0.2, 8.0


def ledger(win, sysl):
    """items in context order: [tool, sz, first_read_call, cleared]. net = (saved, penalty, base carry read cost) in price*chars."""
    n = sum(1 for m in win if m[0] == "assistant")
    k, pend, rec, items = 0, [], [], []
    for role, clen, tclen, tool, _, _ in win:
        if role == "assistant":
            k += 1
            for tl, sz in pend:
                items.append([tl, sz, k, False])
                rec.append((tl, sz, n - k + 1))
            pend = []
            items.append(["", clen + tclen, k + 1, False])
            rec.append(("", clen + tclen, n - k))
        elif role == "tool":
            pend.append((tool, clen))
        else:
            pend.append(("", clen))
    rec.append(("", sysl, n))
    base = sum(sz * max(n - arr + 1, 0) for _, sz, arr, _ in items) + sysl * n
    saved = pen = 0.0
    for b in range(MB, n + 1, MB):
        first = None
        for i, it in enumerate(items):
            if it[0] and not it[3] and it[1] >= SB and it[2] <= b - KB + 1:
                it[3] = True
                saved += it[1] * (n - b) * CR
                if first is None:
                    first = i
        if first is not None:
            pen += sum(x[1] for x in items[first + 1:] if x[2] <= b and not x[3]) * (CW - CR)
    return n, rec, (saved, pen, base * CR)


rows, skipped = [], collections.Counter()
for sid, r in S.items():
    ms = msgs.get(sid, [])
    if not ms:
        skipped["no_msgs"] += 1
        continue
    comp = any(m[4] == 0 for m in ms)
    n, rec, net = 0, [], [0.0, 0.0, 0.0]
    for w in windows(ms):
        a, b, c = ledger(w, r[5])
        n += a
        rec += b
        net = [x + y for x, y in zip(net, c)]
    if abs(n - r[2]) > 0.2 * r[2]:
        skipped["mismatch_compacted" if comp else "mismatch_plain"] += 1
        continue
    rows.append(dict(src=r[1], comp=comp, start=r[4], actual=r[3],
                     chars=sum(sz * rd for _, sz, rd in rec),
                     all8k=sum(max(sz - CAP, 0) * rd for t, sz, rd in rec if t),
                     net=net, sens={"%d_%d" % (K, S): sum(sz * max(rd - K, 0) for t, sz, rd in rec if t and sz >= S) for K in (10, 20, 40) for S in (500, 2000, 8000)},
                     p2=sum(max(sz - CAP, 0) * rd for t, sz, rd in rec if t in P2)))


def stale(L, key="20_2000"):
    return sum(r["sens"][key] for r in L) / sum(r["chars"] for r in L)


def sboot(L, key, B=2000):
    rng = np.random.default_rng(0)
    c = np.array([r["chars"] for r in L], float)
    a = np.array([r["sens"][key] for r in L], float)
    o = [a[i].sum() / c[i].sum() for i in (rng.integers(0, len(L), len(L)) for _ in range(B))]
    return np.percentile(o, [2.5, 97.5]).tolist()


def agg(L):
    ch = sum(r["chars"] for r in L)
    return dict(n=len(L), all8k=sum(r["all8k"] for r in L) / ch, p2=sum(r["p2"] for r in L) / ch)


def boot(L, B=2000):
    rng = np.random.default_rng(0)
    c = np.array([r["chars"] for r in L], float)
    a = np.array([r["all8k"] for r in L], float)
    p = np.array([r["p2"] for r in L], float)
    o = []
    for _ in range(B):
        i = rng.integers(0, len(L), len(L))
        o.append((a[i].sum() / c[i].sum(), p[i].sum() / c[i].sum()))
    o = np.array(o)
    return dict(all8k_ci=np.percentile(o[:, 0], [2.5, 97.5]).tolist(), p2_ci=np.percentile(o[:, 1], [2.5, 97.5]).tolist())


res = dict(half=HALF, T0=T0, split=SPLIT, cpt=CPT, n_framed=len(sess), n_used=len(rows), skipped=dict(skipped), groups={})
for label, f in (("all", lambda r: True), ("compacted", lambda r: r["comp"]), ("plain_r5_baseline", lambda r: not r["comp"])):
    L = [r for r in rows if f(r)]
    if L:
        res[label] = agg(L)
        res[label].update(boot(L))
for src in sorted({r["src"] for r in rows}):
    for comp in (True, False):
        L = [r for r in rows if r["src"] == src and r["comp"] == comp and r["actual"] > 0]
        if len(L) >= 5:
            rr = np.array([r["chars"] / CPT / r["actual"] for r in L])
            g = agg(L)
            res["groups"]["%s/%s" % (src, "comp" if comp else "plain")] = dict(
                n=len(L), recon_over_actual_median=float(np.median(rr)),
                p10_p90=[float(np.percentile(rr, 10)), float(np.percentile(rr, 90))], p2=g["p2"], all8k=g["all8k"],
                actual_tokens=sum(r["actual"] for r in L))
sv, pn, bs = (sum(r["net"][i] for r in rows) for i in range(3))
res["net_batch20"] = dict(gross_share=sv / bs, penalty_share=pn / bs, net_share=(sv - pn) / bs)
_bs = []
for i in range(500):
    ix = np.random.default_rng(i).integers(0, len(rows), len(rows))
    _bs.append(sum(rows[j]["net"][0] - rows[j]["net"][1] for j in ix) / sum(rows[j]["net"][2] for j in ix))
res["net_ci"] = [float(x) for x in np.percentile(_bs, [2.5, 97.5])]
res["stale"] = {k: dict(share=stale(rows, k), ci=sboot(rows, k)) for k in rows[0]["sens"]}
res["stale_by_src"] = {src: stale([r for r in rows if r["src"] == src]) for src in sorted({r["src"] for r in rows})}
act = sorted((r["actual"] for r in rows), reverse=True)
res["top5_session_token_share"] = sum(act[:5]) / sum(act)
res["token_share_compacted_used"] = sum(r["actual"] for r in rows if r["comp"]) / sum(r["actual"] for r in rows)
res["skipped_token_share"] = 1 - sum(r["actual"] for r in rows) / sum(r[3] for r in sess)
print(json.dumps(res, indent=1))
json.dump(res, open(OUT, "w"), indent=1)
