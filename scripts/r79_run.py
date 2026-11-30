import gzip, json, re, sqlite3, collections
from pathlib import Path
import numpy as np

W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
OUT = Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r79_out.json")
sp = json.load(open(W / "toolfail_split.json"))
rows = [json.loads(l) for l in gzip.open(W / "toolfail_rows.jsonl.gz", "rt")]
rows = [r for r in rows if float(r["ts"]) <= sp["until"]]
for r in rows:
    r["ts"] = float(r["ts"]); r["started"] = float(r["started"])
rows.sort(key=lambda r: (r["profile"], r["sid"], r["ts"]))
SLOW = {"approval_timeout", "tool_timeout"}
K = 3
CAP = 4000

# full args from state.db (ro)
need = collections.defaultdict(set)
for r in rows:
    need[r["profile"]].add(r["tcid"])
full = {}
for p, ids in need.items():
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    for (tcs,) in c.execute("select tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                i = tc.get("id") or tc.get("call_id")
                if i in ids:
                    full[(p, i)] = ((tc.get("function") or {}).get("arguments") or "")[:CAP]
        except Exception:
            continue
print("full args", len(full), "of", len(rows), flush=True)

HEAD = re.compile(r"^\s*(?:cd\s+\S+\s*(?:&&|;)\s*)?(?:[A-Za-z_][A-Za-z0-9_]*=\S*\s+)*")


def cmd_of(r):
    a = full.get((r["profile"], r["tcid"])) or r["args"] or ""
    try:
        d = json.loads(a)
        c = d.get("command") if isinstance(d, dict) else None
        if isinstance(c, str):
            return c
    except Exception:
        m = re.search(r'"command"\s*:\s*"((?:[^"\\]|\\.)*)', a)
        if m:
            return m.group(1)
    return a


def shape(r):
    if r["tool"] != "terminal":
        return r["tool"]
    c = cmd_of(r)
    c = HEAD.sub("", c.replace("\\n", "\n"), count=1)
    if "<<" in c:
        return "heredoc"
    if re.match(r"python3?\s+-c\b", c):
        return "pycmd"
    if re.match(r"python3?\s+\S", c):
        return "pyscript"
    if re.match(r"(python3?\s+-m\s+)?pytest\b", c):
        return "pytest"
    if re.match(r"git\b", c):
        return "git"
    if re.match(r"(cp|mv|rm)\b", c):
        return "cp_mv_rm"
    if re.match(r"(ssh|curl|wget)\b", c):
        return "net"
    return "other"


def norm(r):
    return " ".join((cmd_of(r) if r["tool"] == "terminal" else (full.get((r["profile"], r["tcid"])) or r["args"] or "")).split())


for r in rows:
    r["shape"] = shape(r)
    r["norm"] = norm(r)

# sessions
sess = collections.OrderedDict()
for i, r in enumerate(rows):
    sess.setdefault((r["profile"], r["sid"]), []).append(i)

OUTC = ["none", "same", "rewrite", "shift"]


def outcome(idxs, j):
    """idxs: session row indices, j position of the anchor row."""
    a = rows[idxs[j]]
    for k in range(j + 1, min(j + 1 + K, len(idxs))):
        b = rows[idxs[k]]
        if b["cls"] is None:
            if b["norm"] == a["norm"]:
                return "same", k
            if b["shape"] == a["shape"]:
                return "rewrite", k
            return "shift", k
    return "none", None


pos, ctrl = [], []
seen = set()
for key, idxs in sess.items():
    for j, i in enumerate(idxs):
        r = rows[i]
        split = "train" if r["started"] < sp["cutoff"] else "te"
        if r["cls"] in SLOW:
            kk = (key, r["cls"])
            if kk in seen:
                continue
            seen.add(kk)
            o, k = outcome(idxs, j)
            gap = (rows[idxs[j + 1]]["ts"] - r["ts"]) if j + 1 < len(idxs) else None
            pos.append(dict(split=split, sess=key, cls=r["cls"], tool=r["tool"], src=r["source"], shape=r["shape"],
                            out=o, to=(rows[idxs[k]]["shape"] if k is not None else None), gap=gap))
        elif r["cls"] is None:
            o, k = outcome(idxs, j)
            ctrl.append((split, key, (r["tool"], r["source"]), o))
print("pos", len(pos), "ctrl", len(ctrl), flush=True)


def stats(sp_name, rng=None):
    P = [p for p in pos if p["split"] == sp_name]
    C = [c for c in ctrl if c[0] == sp_name]
    return P, C


def pshift(P, C, sessions=None):
    # sessions: list (with repeats) of session keys for bootstrap; None = all
    if sessions is not None:
        cnt = collections.Counter(sessions)
        wP = lambda p: cnt.get(p["sess"], 0)
        wC = lambda c: cnt.get(c[1], 0)
    else:
        wP = wC = lambda x: 1
    n = collections.Counter(); s = 0.0; N = 0.0
    cell_n = collections.Counter(); cell_s = collections.Counter()
    for p in P:
        w = wP(p); n[p["out"]] += w; N += w
    mix = collections.Counter()
    for p in P:
        mix[(p["tool"], p["src"])] += wP(p)
    for c in C:
        w = wC(c)
        cell_n[c[2]] += w
        if c[3] == "shift":
            cell_s[c[2]] += w
    num = den = 0.0
    for cell, m in mix.items():
        if cell_n[cell] > 0:
            num += m * cell_s[cell] / cell_n[cell]; den += m
    ctrl_sh = num / den if den else float("nan")
    ps = n["shift"] / N if N else float("nan")
    return dict(N=N, out={o: n[o] / N if N else float("nan") for o in OUTC}, p_shift=ps, ctrl_shift=ctrl_sh,
                diff=ps - ctrl_sh, mix_cov=den / sum(mix.values()) if mix else float("nan"))


res = {}
for name in ["train", "te"]:
    P, C = stats(name)
    base = pshift(P, C)
    rng = np.random.default_rng(1)
    keys = sorted({p["sess"] for p in P} | {c[1] for c in C})
    psess = sorted({p["sess"] for p in P})
    diffs, shs = [], []
    for _ in range(500):
        # joint bootstrap: resample all sessions once; positives and controls both from that draw
        ck = [keys[i] for i in rng.integers(0, len(keys), len(keys))]
        d = pshift(P, C, ck)
        if d["N"] > 0:
            diffs.append(d["diff"]); shs.append(d["p_shift"])
    base["ci_diff"] = [float(np.nanpercentile(diffs, 2.5)), float(np.nanpercentile(diffs, 97.5))]
    base["ci_shift"] = [float(np.nanpercentile(shs, 2.5)), float(np.nanpercentile(shs, 97.5))]
    byc = {}
    for cls in SLOW:
        Pc = [p for p in P if p["cls"] == cls]
        n = collections.Counter(p["out"] for p in Pc)
        byc[cls] = {"n": len(Pc), **{o: n[o] for o in OUTC}}
    base["by_cls"] = byc
    gaps = collections.defaultdict(list)
    for p in P:
        if p["gap"] is not None:
            gaps[p["out"]].append(p["gap"])
    base["gap_h"] = {o: {"n": len(v), "sum_h": sum(v) / 3600, "median_s": float(np.median(v)) if v else None} for o, v in gaps.items()}
    ft = collections.Counter((p["shape"], p["to"]) for p in P if p["out"] == "shift")
    base["top_pairs"] = [[list(k), v] for k, v in ft.most_common(10)]
    base["fail_shapes"] = collections.Counter(p["shape"] for p in P).most_common(8)
    res[name] = base

# secondary: top-1 working shape given failing shape (train map) coverage of te shifts, vs control top-1
trP = [p for p in pos if p["split"] == "train" and p["out"] == "shift"]
mp = {}
for sh in {p["shape"] for p in trP}:
    mp[sh] = collections.Counter(p["to"] for p in trP if p["shape"] == sh).most_common(1)[0][0]
teS = [p for p in pos if p["split"] == "te" and p["out"] == "shift"]
cov = sum(mp.get(p["shape"]) == p["to"] for p in teS) / len(teS) if teS else None
res["secondary_top1_cov_te"] = {"n_te_shift": len(teS), "cov": cov, "map": mp}
json.dump(res, open(OUT, "w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))
