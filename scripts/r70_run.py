import json, sqlite3
from pathlib import Path as P
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r62_run.py").read().split("def evalset")[0]
g = {}
exec(compile(src, "r62_head", "exec"), g)
np, T, first, tr, vec_proto = (g[k] for k in ["np", "T", "first", "tr", "vec"])
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

RT = {}
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{P.home()}/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    for tcid, ts in c.execute("select tool_call_id, timestamp from messages where role='tool' and tool_call_id is not null and active=1"):
        RT[(p, tcid)] = ts

f = first(tr)
rr = [r for r, k in zip(tr, f | np.array([r["cls"] is None for r in tr])) if k]
cls = np.array([r["cls"] or "" for r in rr])
pos = cls != ""
y = pos.astype(int)
sess = np.array([r["profile"] + r["sid"] for r in rr])
txt = [T.text(r) for r in rr]
dur = np.array([max(0.0, (RT[(r["profile"], r["tcid"])] - r["ts"]) / 3600) if (r["profile"], r["tcid"]) in RT else 0.0 for r in rr])
big = (cls == "approval_timeout") | (cls == "tool_timeout")
hw = np.where(pos, np.where(big, dur, 0.02), 0.0)  # eval hours weight
CW = {"approval_timeout": 0.286, "tool_timeout": 0.067}
wc = np.array([CW.get(c, 0.02) if c else 0.0 for c in cls])
sw_var = np.where(pos, wc / wc[pos].mean(), 1.0)
print("train rows", len(rr), "pos", int(pos.sum()), {c: int((cls == c).sum()) for c in sorted(set(cls) - {""})}, "hours total", round(hw.sum(), 2))

oof = {"base": np.zeros(len(rr)), "var": np.zeros(len(rr))}
fire = {a: np.zeros(len(rr), bool) for a in oof}
for tri, tei in GroupKFold(5).split(txt, y, sess):
    v = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
    X = v.fit_transform([txt[i] for i in tri])
    Xt = v.transform([txt[i] for i in tei])
    k = int(0.10 * len(tei))
    for a, sw in (("base", None), ("var", sw_var[tri])):
        m = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, y[tri], sample_weight=sw)
        s = m.predict_proba(Xt)[:, 1]
        o = np.lexsort((np.arange(len(tei)), -s))[:k]
        fire[a][tei[o]] = True


def metrics(idx):
    out = {}
    for a in fire:
        fi = fire[a][idx]
        p = pos[idx]
        gm = p & ~big[idx]
        out[a] = {"hours": float(hw[idx][fi].sum() / hw[idx].sum()), "count": float(fi[p].mean()), "guard": float(fi[gm].mean()),
                  "approval": float(fi[cls[idx] == "approval_timeout"].mean()), "tt": float(fi[cls[idx] == "tool_timeout"].mean())}
    return out


allidx = np.arange(len(rr))
res = metrics(allidx)
d = {m: res["var"][m] - res["base"][m] for m in res["base"]}
us = np.unique(sess)
mem = {s: np.where(sess == s)[0] for s in us}
rng = np.random.default_rng(1)
bs = []
for _ in range(300):
    idx = np.concatenate([mem[s] for s in rng.choice(us, len(us))])
    r_ = metrics(idx)
    bs.append({m: r_["var"][m] - r_["base"][m] for m in ("hours", "count", "guard")})
ci = {m: [float(np.percentile([b[m] for b in bs], 2.5)), float(np.percentile([b[m] for b in bs], 97.5))] for m in ("hours", "count", "guard")}
out = {"res": res, "diff": d, "ci": ci}
print(json.dumps(out, indent=1))
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/wt/failures/results/r70_out.json", "w"), indent=1)
