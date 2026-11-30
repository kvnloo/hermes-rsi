import json
from pathlib import Path
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r62_run.py").read().split("def evalset")[0]
g = {}
exec(compile(src, "r62_head", "exec"), g)
np, T = g["np"], g["T"]
first, vec, m_pool, m_ovr, te, sec = g["first"], g["vec"], g["m_pool"], g["m_ovr"], g["te"], g["sec"]
E = 0.02


def top(s, m, kk):
    o = np.lexsort((np.arange(len(s)), -np.where(m, s, -1e9)))[:kk]
    f = np.zeros(len(s), bool)
    f[o] = True
    return f


def evalset(rows):
    f = first(rows)
    keep = f | np.array([r["cls"] is None for r in rows])
    rr = [r for r, k_ in zip(rows, keep) if k_]
    Xr = vec.transform([T.text(r) for r in rr])
    pp, po = m_pool.predict_proba(Xr)[:, 1], m_ovr.predict_proba(Xr)[:, 1]
    n = len(rr)
    k, e = int(0.10 * n), int(E * n)
    ALL = np.ones(n, bool)
    term = np.array([r["tool"] == "terminal" for r in rr])
    f0 = top(pp, ALL, k)
    fire = {"base": top(pp, ALL, k + e), "variant": f0 | top(po, term & ~f0, e)}
    cls = np.array([r["cls"] or "" for r in rr])
    pos = cls != ""
    sess = np.array([r["profile"] + r["sid"] for r in rr])
    ms = {"tool_timeout": cls == "tool_timeout", "approval_timeout": cls == "approval_timeout", "pooled": pos}
    out = {"rows": n, "k": k, "e": e, "fires": {a: int(v.sum()) for a, v in fire.items()}}
    for l, m in ms.items():
        out[l] = {"n": int(m.sum()), "base": float(fire["base"][m].mean()), "variant": float(fire["variant"][m].mean()),
                  "base_hits": int(fire["base"][m].sum()), "variant_hits": int(fire["variant"][m].sum())}
    out["false_share"] = {a: float(1 - pos[v].mean()) for a, v in fire.items()}
    mt = ms["tool_timeout"]
    out["extra_slot_hits_tt"] = {"ovr_extra": int((mt & fire["variant"] & ~f0).sum()), "pooled_k_to_k_plus_e": int((mt & fire["base"] & ~f0).sum())}
    us = np.unique(sess)
    members = {s: np.where(sess == s)[0] for s in us}
    rng = np.random.default_rng(1)
    d = {l: [] for l in ms}
    for _ in range(500):
        idx = np.concatenate([members[s] for s in us[rng.integers(0, len(us), len(us))]])
        for l, m in ms.items():
            mm = m[idx]
            if mm.sum():
                d[l].append(float(fire["variant"][idx][mm].mean() - fire["base"][idx][mm].mean()))
    for l in d:
        out[l]["delta"] = out[l]["variant"] - out[l]["base"]
        out[l]["delta_ci"] = [float(np.percentile(d[l], 2.5)), float(np.percentile(d[l], 97.5))]
    return out


res = {"test_split": evalset(te), "r23_r60_pooled": evalset(sec)}
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r63_out.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
