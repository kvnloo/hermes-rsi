"""R7: slow-label LR (r6 comparator) + session-state features vs plain LR, equal N. Features use only past info (rts<=cts of prior slow
failures in same session), computed over ALL rows then split, so sessions straddling the cutoff keep priors.
Usage: st_r7.py inner  -> picks (scale, C) on inner time split of train (75/25), prints gate
       st_r7.py test <scale> <C> <out_json>  -> pre-registered test, N=3010 hard-coded.
Pre-registered metric: paired session-bootstrap diff in HITS (state LR - plain LR) at equal N; KEEP if CI lower > 0, DROP if upper < 0.
Train gate: inner-split relative hit gain < 5% -> DROP on train evidence, test not run. Hours secondary."""
import json, pickle, random, sys
from collections import defaultdict
from pathlib import Path
import numpy as np, scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import rep_common_r6 as C
W = C.W
rows = pickle.load(open(W / "r5_calls.pkl", "rb"))
S = json.loads((W / "toolfail_split.json").read_text())
rows = [r for r in rows if r["cts"] <= S["until"]]


def state(rows):
    F = np.zeros((len(rows), 6))
    by = defaultdict(list)
    for i, r in enumerate(rows):
        by[(r["profile"], r["sid"])].append(i)
    for ids in by.values():
        fails = [i for i in ids if rows[i]["cls"] in C.SLOW]
        if not fails:
            continue
        fk = {i: C.keys(rows[i]) for i in fails}
        for i in ids:
            prior = [j for j in fails if j != i and (rows[j]["rts"] or 9e18) <= (rows[i]["cts"] or 0)]
            if not prior:
                continue
            ki = C.keys(rows[i])
            F[i, 0] = 1
            for k, d in ((1, "tool"), (2, "head"), (3, "sig")):
                F[i, k] = any(fk[j][d] == ki[d] for j in prior)
            F[i, 4] = min(len(prior), 5) / 5
            F[i, 5] = 1 / (1 + (rows[i]["cts"] - max(rows[j]["rts"] for j in prior)) / 600)
    return F


Fall = state(rows)


def text(r):
    return r["tool"] + " " + r["source"] + " " + r["args"][:500]


def isslow(i):
    return rows[i]["cls"] in C.SLOW


def fitscore(trI, teI, scale, Cc):
    y = np.array([isslow(i) for i in trI])
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
    Xa = vec.fit_transform([text(rows[i]) for i in trI])
    Xb = vec.transform([text(rows[i]) for i in teI])
    out = {}
    for name, sc in (("base", 0.0), ("state", scale)):
        A = sp.hstack([Xa, sp.csr_matrix(Fall[trI] * sc)]).tocsr()
        B = sp.hstack([Xb, sp.csr_matrix(Fall[teI] * sc)]).tocsr()
        out[name] = LogisticRegression(C=Cc, max_iter=3000, class_weight="balanced").fit(A, y).decision_function(B)
    return out


def top(s, teI, N):
    f = np.zeros(len(teI), bool)
    f[np.argsort(-s)[:N]] = True
    return f, np.array([isslow(i) for i in teI])


if sys.argv[1] == "inner":
    tr = sorted([i for i, r in enumerate(rows) if r["started"] < S["cutoff"]], key=lambda i: rows[i]["started"])
    k = int(len(tr) * .75)
    a, b = np.array(tr[:k]), np.array(tr[k:])
    N = int(.063 * len(b))
    print("inner val", len(b), "slow", sum(isslow(i) for i in b), "N", N)
    for sc in (0.3, 1, 3):
        for Cc in (1.0, 3.0):
            o = fitscore(a, b, sc, Cc)
            r = {}
            for n in o:
                f, y = top(o[n], b, N)
                r[n] = int((f & y).sum())
            print(sc, Cc, r, "rel gain", round((r["state"] - r["base"]) / max(1, r["base"]), 3), flush=True)
else:
    scale, Cc, out = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    tr = np.array([i for i, r in enumerate(rows) if r["started"] < S["cutoff"]])
    te = np.array([i for i, r in enumerate(rows) if r["started"] >= S["cutoff"]])
    N = 3010
    o = fitscore(tr, te, scale, Cc)
    gap = np.array([rows[i]["gap"] for i in te]) / 3600
    fb, y = top(o["base"], te, N)
    fs, _ = top(o["state"], te, N)

    def st(f):
        h = f & y
        return dict(fires=int(f.sum()), hits=int(h.sum()), prec=float(h.sum() / f.sum()), hours=float(gap[h].sum()), recall=float(h.sum() / y.sum()))

    keys = [(rows[i]["profile"], rows[i]["sid"]) for i in te]
    uk = sorted(set(keys))
    idx = {k: [] for k in uk}
    for j, k in enumerate(keys):
        idx[k].append(j)
    rng = random.Random(0)
    dh, dhr = [], []
    for _ in range(2000):
        ii = np.concatenate([idx[uk[rng.randrange(len(uk))]] for _ in range(len(uk))]).astype(int)
        a, b = fs[ii] & y[ii], fb[ii] & y[ii]
        dh.append(a.sum() - b.sum())
        dhr.append(gap[ii][a].sum() - gap[ii][b].sum())
    ci = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
    trk = {(rows[i]["profile"], rows[i]["sid"]) for i in tr}
    res = dict(scale=scale, C=Cc, N=N, base=st(fb), state=st(fs), diff_hits_ci=ci(dh), diff_hours_ci=ci(dhr), slow=int(y.sum()),
               straddle_sessions=len(trk & set(keys)), overlap=int((fb & fs & y).sum()))
    print(json.dumps(res, indent=1))
    Path(out).write_text(json.dumps(res, indent=1))
