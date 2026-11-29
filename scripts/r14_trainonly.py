"""r14: train-only refit of the gate, then top-50% thinning of would-fire hermes test turns. Prereg: notes/r14_prereg.md.
Nothing is written under work/; results go to RES. Does not call hermes."""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/sidecar")
from rsi_sidecar import harness as H, model as M, __main__ as CLI, labels as L
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score as AUC

ROOT = Path("/Volumes/sandbox/tek/rsi-lab/wt/tokenomics")
work = Path("/Volumes/sandbox/tek/rsi-lab/work/tokenomics")
RES = Path("/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results")
RES.mkdir(exist_ok=True)
src = (ROOT / "__init__.py").read_text()
ns = {}
exec(src[src.index("MUTATION_TOOLS"):src.index("def arm_of")], ns)
evidence_present = ns["evidence_present"]
d = H.load(work, CLI.turns_of(work), L.load(work / "labels.json"))
tr, te = ~d.test, d.test
import os
LEAK = len(sys.argv) > 1 and sys.argv[1] == "leak"  # post hoc positive control: fit on ALL turns incl. test, seed 0 only
if LEAK:
    tr = np.ones_like(tr)
ver = json.loads((work / "current.json").read_text())["version"]
shipped = json.loads((work / "models" / ver / "modes.json").read_text())
sh_cent = np.load(work / "models" / ver / "bank.npz")["centers"]
clf = M.CorrectionClassifier.fit(d.emb["next"][tr], d.y[tr])
hist = M.history_features(d.turns, clf(d.emb["ask"]))
x = np.hstack([d.base, hist])
hermes = np.array([t.agent == "hermes" for t in d.turns]) & te
sid = np.array([t.sid for t in d.turns])
edit = np.array([int(any(n in ("patch", "write_file") for n in t.tools)) for t in d.turns])
bank = np.where(tr & (d.y == 1))[0]
nxt = H.unit(d.emb["next"])
km = KMeans(H.N_MODES, n_init=10, random_state=0).fit(nxt[bank])
cent = H.unit(km.cluster_centers_)
cos = cent @ sh_cent.T
mp = cos.argmax(1)
print("mode map train->shipped", mp.tolist(), "cos", np.round(cos.max(1), 2).tolist())
ev_map = [shipped[int(j)].get("evidence", "run") for j in mp]
print("ev_map", ev_map)
out = {"n_test": int(te.sum()), "n_hermes_test": int(hermes.sum()), "mode_map": mp.tolist(), "ev_map": ev_map, "seeds": {}}
rng = np.random.default_rng(0)
herm_idx = np.where(hermes)[0]


def counts(idx, w, p, y):
    wi = idx[w[idx] == 1]
    if len(wi) < 4:
        return None
    top = wi[np.argsort(-p[wi], kind="stable")[: len(wi) // 2]]
    return len(wi), int(y[wi].sum()), len(top), int(y[top].sum())


def edit_expect(wi, y):
    k = len(wi) // 2
    e = edit[wi]
    ne = int(e.sum())
    nr = len(wi) - ne
    ce, cr = y[wi][e == 1].sum(), y[wi][e == 0].sum()
    if ne and k <= ne:
        return k * ce / ne
    return ce + (k - ne) * cr / max(nr, 1)


y = d.y
for seed in ((0,) if LEAK else (0, 1, 2)):
    wm = M.train(x[tr], d.emb["next"][tr], objective="nce", seed=seed)
    lat = wm.predict(x)
    z = np.hstack([x, lat])
    gate = LogisticRegression(C=0.3, max_iter=4000, class_weight="balanced").fit(z[tr], y[tr])
    full_p = np.zeros(len(y))
    full_p[te] = gate.predict_proba(z[te])[:, 1]
    mode = (H.unit(lat) @ cent.T).argmax(1)
    res = {"auc_all_test_harness_path": float(AUC(y[te], full_p[te])), "auc_hermes": float(AUC(y[herm_idx], full_p[herm_idx]))}
    for evname in ("mapped", "allrun"):
        w = np.zeros(len(y), int)
        for i in herm_idx:
            ev = ev_map[mode[i]] if evname == "mapped" else "run"
            w[i] = int(not evidence_present(list(d.turns[i].tools), ev))
        A_f, A_c, V_f, V_c = counts(herm_idx, w, full_p, y)
        wi = herm_idx[w[herm_idx] == 1]
        ee = edit_expect(wi, y)
        point = (V_f / V_c) / (A_f / A_c) - 1 if V_c else None
        ids = sorted(set(sid[herm_idx]))
        by = {u: herm_idx[sid[herm_idx] == u] for u in ids}
        dd, ret, dm, drop = [], [], [], 0
        for _ in range(1000):
            idx = np.concatenate([by[u] for u in rng.choice(ids, len(ids))])
            s = counts(idx, w, full_p, y)
            if s is None or s[3] == 0 or s[1] == 0:
                drop += 1
                continue
            dd.append((s[2] / s[3]) / (s[0] / s[1]) - 1)
            ret.append(s[3] / s[1])
            wb = idx[w[idx] == 1]
            dm.append(s[3] - edit_expect(wb, y))
        res[evname] = {"would_fire": A_f, "catches": A_c, "top_catches": V_c, "fires_per_catch_A": A_f / A_c,
                       "fires_per_catch_V": V_f / max(V_c, 1), "rel_diff": point, "ci": np.percentile(dd, [2.5, 97.5]).tolist(),
                       "retained": V_c / A_c, "retained_ci": np.percentile(ret, [2.5, 97.5]).tolist(), "boot_dropped": drop,
                       "edit_expected_catches": float(ee), "model_minus_edit_ci": np.percentile(dm, [2.5, 50, 97.5]).tolist(),
                       "frac_edit_among_wouldfire": float(edit[wi].mean())}
    out["seeds"][seed] = res
    print("seed", seed, json.dumps(res, indent=1, default=float))
(RES / ("r14_leakctl.json" if LEAK else "r14_trainonly.json")).write_text(json.dumps(out, indent=1, default=float))
