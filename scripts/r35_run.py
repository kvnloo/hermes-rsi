"""Round 35: oracle net token share in recovery span after tool_timeout calls (see r35_prereg.md)."""
import sqlite3, collections, json, pickle, random
import numpy as np

T0 = 1795336911.917302
K = 5
OUT = "/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r35_out_v2.json"
rows = pickle.load(open("/Volumes/sandbox/tek/rsi-lab/work/failures/r5_calls.pkl", "rb"))
LAB = {}
for r in rows:
    if r["profile"] == "tek":
        LAB[int(r["rid"])] = r["cls"]
db = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
sess = db.execute(
    "select s.id, s.source, s.api_call_count, s.started_at, coalesce(length(p.prompt),0) from sessions s "
    "left join system_prompts p on p.hash=s.system_prompt_hash "
    "where s.started_at>=? and s.api_call_count>0 and s.model='claude-opus-5-5'", (T0,)).fetchall()
SPLIT = float(np.median([r[3] for r in sess]))
sess = [r for r in sess if r[3] >= SPLIT]  # late
S = {r[0]: r for r in sess}
msgs = collections.defaultdict(list)
q = ("select m.session_id, m.id, m.role, coalesce(length(coalesce(m.api_content,m.content)),0), coalesce(length(m.tool_calls),0), "
     "coalesce(m.tool_name,''), m.active, m._compressed_summary from messages m join sessions s on s.id=m.session_id "
     "where s.started_at>=? and s.model='claude-opus-5-5' order by m.session_id, m.id")
for r in db.execute(q, (T0,)):
    if r[0] in S:
        msgs[r[0]].append(r[1:])


def windows(items):  # r16 logic; item = (id, role, clen, tclen, tool, act)
    wins, cur = [], []
    for m in (x for x in items if x[5] == 0):
        if m[6] == 1 and cur:
            wins.append(cur); cur = []
        cur.append(m)
    if cur:
        wins.append(cur)
    act = [x for x in items if x[5] == 1]
    if act:
        wins.append(act)
    return wins


def span_len(seq, i):
    k0, tool = seq[i][0], seq[i][1]
    for j in range(i + 1, len(seq)):
        if seq[j][0] > k0 + K: return K
        if seq[j][1] == tool and seq[j][2] is None: return seq[j][0] - k0
    return K


def span(seq, i, callctx):
    """seq: list of (k, tool, cls, mid) for tool msgs. anchor index i. cost of calls after anchor until next same-tool success, cap K."""
    k0, tool = seq[i][0], seq[i][1]
    end = k0 + K
    for j in range(i + 1, len(seq)):
        if seq[j][0] > end:
            break
        if seq[j][1] == tool and seq[j][2] is None:
            end = min(end, seq[j][0]); break
    return sum(callctx[k0 + 1:end + 1])


rng = random.Random(0)
cov = [0, 0]; capn = [0, 0]; tail_cost = 0.0; PK = max(r['cts'] if isinstance(r['cts'], float) else float(r['cts']) for r in rows)
per = []  # per-session dict
tot_all = ncalls = nto = 0
skipped = 0
for sid, r in S.items():
    ms = msgs.get(sid, [])
    if not ms:
        continue
    ncall = 0; tot = 0; wl = []
    for w in windows(ms):
        ctx, k, callctx, seq = r[4], -1, [], []
        for mid, role, clen, tclen, tool, act, summ in w:
            if role == "assistant":
                k += 1; callctx.append(ctx); ctx += clen + tclen
            elif role == "tool":
                ctx += clen
                seq.append((k, tool, LAB.get(mid), mid)); cov[0] += mid in LAB; cov[1] += 1
            else:
                ctx += clen
        ncall += k + 1; tot += sum(callctx); wl.append((seq, callctx))
    if abs(ncall - r[2]) > 0.2 * r[2]:
        skipped += 1; continue
    tail_cost_s = [0.0]
    ts = pc = 0.0; nt = npair = ndrop = 0; fr_ts = 0.0
    for seq, callctx in wl:
        tidx = [i for i, s in enumerate(seq) if s[2] == "tool_timeout"]
        nt += len(tidx)
        tk = [seq[i][0] for i in tidx]
        if tidx: tail_cost_s[0] += sum(callctx[seq[tidx[0]][0] + 1:])
        for i in tidx:
            cand = [j for j, s in enumerate(seq) if s[1] == seq[i][1] and s[2] is None and all(abs(s[0] - x) > K for x in tk)]
            if not cand:
                ndrop += 1; continue
            j = rng.choice(cand)
            capn[1] += 1; capn[0] += (span_len(seq, i) >= K)
            ts += span(seq, i, callctx); pc += span(seq, j, callctx); npair += 1
    per.append(dict(sid=sid, src=r[1], tot=tot, calls=ncall, nt=nt, npair=npair, ndrop=ndrop, ts=ts, pc=pc, tail=tail_cost_s[0]))

T = sum(p["tot"] for p in per); C = sum(p["calls"] for p in per); NT = sum(p["nt"] for p in per)
net = sum(p["ts"] - p["pc"] for p in per) / T
a = np.array([p["ts"] - p["pc"] for p in per]); t = np.array([p["tot"] for p in per], float)
R = np.random.default_rng(0); bs = []
for _ in range(2000):
    i = R.integers(0, len(per), len(per)); bs.append(a[i].sum() / t[i].sum())
out = dict(n_sess=len(per), skipped=skipped, calls=C, timeouts=NT, rate=NT / C, paired=sum(p["npair"] for p in per),
           dropped=sum(p["ndrop"] for p in per), ts_share=sum(p["ts"] for p in per) / T, pc_share=sum(p["pc"] for p in per) / T,
           net_share=net, ci=np.percentile(bs, [2.5, 97.5]).tolist(), bar=0.05, label_coverage=cov[0] / cov[1], span_cap_frac=capn[0] / max(capn[1], 1), posthoc_tail_share=sum(p['tail'] for p in per) / T, frame_max_started=max(r[3] for r in sess), pkl_max_cts=PK, control_ok=bool(0.0005 <= NT / C <= 0.006),
           bar_met=bool(net >= 0.05))
print(json.dumps(out, indent=1)); json.dump(out, open(OUT, "w"), indent=1)
