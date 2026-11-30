import json, sqlite3
from pathlib import Path as P
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r62_run.py").read().split("def evalset")[0]
g = {}
exec(compile(src, "r62_head", "exec"), g)
np, T, first, tr = (g[k] for k in ["np", "T", "first", "tr"])
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

CAP = 4000
f = first(tr)
rr = [r for r, k in zip(tr, f | np.array([r["cls"] is None for r in tr])) if k]
need = {}
for r in rr:
    need.setdefault(r["profile"], set()).add(r["tcid"])
full = {}
for p, ids in need.items():
    c = sqlite3.connect(f"file:{P.home()}/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    for tcs in c.execute("select tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs[0]):
                i = tc.get("id") or tc.get("call_id")
                if i in ids:
                    full[(p, i)] = ((tc.get("function") or {}).get("arguments") or "")[:CAP]
        except Exception:
            continue
miss = 0
txt_b, txt_v = [], []
longer = 0
for r in rr:
    a = full.get((r["profile"], r["tcid"]))
    if a is None:
        miss += 1
        a = r["args"]
    longer += len(a) > 500
    txt_b.append(T.text(r))
    txt_v.append(T.text({**r, "args": a}))
cls = np.array([r["cls"] or "" for r in rr])
pos = cls != ""
y = pos.astype(int)
sess = np.array([r["profile"] + r["sid"] for r in rr])
print("rows", len(rr), "pos", int(pos.sum()), "missing in db", miss, "args>500 share", round(longer / len(rr), 3))
assert all(a[:len(T.text(r))] is not None for a, r in zip(txt_b, rr))

fire = {"base": np.zeros(len(rr), bool), "var": np.zeros(len(rr), bool)}
for tri, tei in GroupKFold(5).split(txt_b, y, sess):
    k = int(0.10 * len(tei))
    for a, txt in (("base", txt_b), ("var", txt_v)):
        v = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
        X = v.fit_transform([txt[i] for i in tri])
        Xt = v.transform([txt[i] for i in tei])
        m = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, y[tri])
        s = m.predict_proba(Xt)[:, 1]
        o = np.lexsort((np.arange(len(tei)), -s))[:k]
        fire[a][tei[o]] = True

big = (cls == "approval_timeout") | (cls == "tool_timeout")


def metrics(idx):
    out = {}
    for a in fire:
        fi = fire[a][idx]
        p = pos[idx]
        out[a] = {"count": float(fi[p].mean()), "approval": float(fi[cls[idx] == "approval_timeout"].mean()),
                  "tt": float(fi[cls[idx] == "tool_timeout"].mean()), "guard": float(fi[p & ~big[idx]].mean()), "rate": float(fi.mean())}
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
    bs.append({m: r_["var"][m] - r_["base"][m] for m in ("approval", "count", "tt", "guard")})
ci = {m: [float(np.percentile([b[m] for b in bs if b[m] == b[m]], 2.5)), float(np.percentile([b[m] for b in bs if b[m] == b[m]], 97.5))] for m in ("approval", "count", "tt", "guard")}
out = {"n": len(rr), "missing": miss, "longer_share": longer / len(rr), "res": res, "diff": d, "ci": ci}
print(json.dumps(out, indent=1))
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/wt/failures/results/r72_out.json", "w"), indent=1)
