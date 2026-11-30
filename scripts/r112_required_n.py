"""r112: required n for an external T1/T2 test (rule: notes/r112_rule.md). Frozen split per-query spread; p7 counts only.
usage: python -I r112_required_n.py <sidecar_dir> <work_root> <out.json>"""
import json, math, os, sqlite3, sys
from pathlib import Path

root = Path(sys.argv[2])
os.environ.update(HF_HOME=str(root / "velocity/hf_home"), HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
sys.path.insert(0, sys.argv[1])
import numpy as np
from sklearn.cluster import KMeans
from rsi_sidecar import harness as H, model as M, labels as L
from rsi_sidecar.__main__ import turns_of
from rsi_sidecar.sources import Turn

work = root / "velocity"
lab = L.load(work / "labels.json")
turns = [t for t in turns_of(work) if t.key in lab]
z = np.load(work / "emb.npz")
assert np.array_equal(z["keys"], np.array([t.key for t in turns])), "emb cache mismatch; refusing to re-embed"
cutoff = json.loads((work / "harness.json").read_text())["cutoff"]
test = np.array([t.started >= cutoff for t in turns])
tr, te = ~test, test
y = np.array([lab[t.key] for t in turns])
nxt = H.unit(z["next"])
x = np.hstack([z["ask"], z["reply"], M.tool_counts(turns, M.tool_vocab(turns))])
bank, q = np.where(tr & (y == 1))[0], np.where(te & (y == 1))[0]
truth = nxt[q]
lats = [M.train(x[tr], z["next"][tr], objective="mse", seed=s).predict(x) for s in (0, 1, 2)]

central = bank[np.argsort(-(H.unit(nxt[bank].mean(0)) @ nxt[bank].T))[:H.K_RETRIEVE]]
c_sim = (truth @ nxt[central].T).mean(1)
l_sim = np.mean([np.einsum("qd,qkd->qk", truth, nxt[bank[np.argsort(-(H.unit(l[q]) @ nxt[bank].T), 1)[:, :H.K_RETRIEVE]]]).mean(1)
                 for l in lats], 0)
km = KMeans(H.N_MODES, n_init=10, random_state=0).fit(nxt[bank])
mode = km.predict(truth)
maj = np.bincount(km.labels_).argmax()
m_hit = (mode == maj).astype(float)
l_hit = np.mean([(np.argmax(H.unit(l[q]) @ H.unit(km.cluster_centers_).T, 1) == mode).astype(float) for l in lats], 0)

sids = np.array([turns[i].sid for i in q])
uniq = np.unique(sids)
idx = [np.where(sids == s)[0] for s in uniq]
res = {"frozen_queries": len(q), "frozen_sessions": len(uniq), "bank": len(bank)}
for name, a, b in (("T1", l_sim, c_sim), ("T2", l_hit, m_hit)):
    d = a - b
    rng = np.random.default_rng(0)
    boots = np.array([d[np.concatenate([idx[i] for i in rng.integers(0, len(idx), len(idx))])].mean() for _ in range(4000)])
    sd, eff = float(d.std(ddof=1)), float(d.mean())
    deff = float(boots.var() / (sd ** 2 / len(d)))
    need = {f"effect_x{f}_deff_{dn}": math.ceil(dv * (sd * (1.96 + 0.8416) / (eff * f)) ** 2)
            for f in (1.0, 0.5) for dn, dv in (("frozen", deff), ("1", 1.0))}
    res[name] = {"latent": float(a.mean()), "control": float(b.mean()), "diff": eff,
                 "ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))], "sd": sd, "deff": deff,
                 "need_80pct": need}

# p7: counts only
c = sqlite3.connect("file:" + os.path.expanduser("~/.hermes/profiles/tek/state.db") + "?mode=ro", uri=True)
tek = {r[0] for r in c.execute("select id from sessions")}
c.close()
p7 = [Turn.from_json(l) for l in open(root / "p7/turns.jsonl")]
plab = json.load(open(root / "p7/labels.json"))
frozen_sids = {t.sid for t in turns}
frozen_asks = {t.ask.strip() for t in turns}
tk = [t for t in p7 if t.sid in tek and t.key in plab]
pos = [t for t in tk if plab[t.key] == 1 and t.next.strip() and t.sid not in frozen_sids]
dedup = list({t.ask.strip(): t for t in pos}.values())
fresh = [t for t in dedup if t.ask.strip() not in frozen_asks]
res["p7_tek"] = {"labelled": len(tk), "positives_next_nonempty": len(pos), "dedup_ask": len(dedup),
                 "dedup_sessions": len({t.sid for t in dedup}), "dedup_not_in_frozen_asks": len(fresh)}
avail = len(dedup)
expected = avail * 1000 / 253
res["available"], res["expected_after_labelling"] = avail, expected
for name in ("T1", "T2"):
    n = res[name]["need_80pct"]["effect_x0.5_deff_frozen"]
    res[name]["decision"] = ("DROP (effect <= 0)" if res[name]["diff"] <= 0 else
                             "PREREG" if n <= avail else "LABEL" if n <= expected else "DROP")
Path(sys.argv[3]).write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
