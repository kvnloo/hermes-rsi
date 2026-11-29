"""r20: train-only operating point at OOF precision 0.5. Usage: python -I r20_run.py <work_dir> <out_json>"""
import collections
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import toolfail as T

work, out = Path(sys.argv[1]), Path(sys.argv[2])
H = Path.home() / ".hermes/profiles"
sp = json.loads((work / "toolfail_split.json").read_text())
rows = []
for p in ("tek", "poteto", "pc"):
    rows += T.extract(str(H / p / "state.db"), p)
rows = [r for r in rows if r["ts"] <= sp["until"]]
rows.sort(key=lambda r: r["ts"])
cut = sp["cutoff"]
test = np.array([r["started"] >= cut for r in rows])
y = np.array([r["cls"] is not None for r in rows])
seen, keep = set(), np.ones(len(rows), bool)
for i, r in enumerate(rows):
    if r["cls"] and test[i]:
        k = (r["profile"], r["sid"], r["cls"])
        keep[i] = k not in seen
        seen.add(k)
tr, te = ~test, test & keep
print("rows", len(rows), "train", tr.sum(), "pos", y[tr].sum(), "test", te.sum(), "pos", y[te].sum())
txt = [T.text(r) for r in rows]
tri = np.where(tr)[0]
import zlib
sids = np.array([zlib.crc32(f'{rows[i]["profile"]}/{rows[i]["sid"]}'.encode()) for i in range(len(rows))])


def thr_from_oof(oof_p, oof_y, target=0.5, minfire=20):
    o = np.argsort(-oof_p)
    prec = np.cumsum(oof_y[o]) / np.arange(1, len(o) + 1)
    ok = np.where((prec >= target) & (np.arange(1, len(o) + 1) >= minfire))[0]
    if not len(ok):
        return None, float(prec[minfire - 1:].max())
    return float(oof_p[o][ok.max()]), float(prec[ok.max()])


def fit_score(kind, tr_idx, ap_idx):
    if kind == "prior":
        g = y[tr_idx].mean()
        c = collections.defaultdict(lambda: [0, 0])
        for i in tr_idx:
            k = (rows[i]["tool"], rows[i]["source"]); c[k][0] += int(y[i]); c[k][1] += 1
        return np.array([(c[(rows[i]["tool"], rows[i]["source"])][0] + 5 * g) / (c[(rows[i]["tool"], rows[i]["source"])][1] + 5) for i in ap_idx])
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
    X = vec.fit_transform([txt[i] for i in tr_idx])
    clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, y[tr_idx])
    return clf.predict_proba(vec.transform([txt[i] for i in ap_idx]))[:, 1]


ug = np.unique(sids[tri]); rng = np.random.default_rng(0); rng.shuffle(ug)
fold_of = {g: j % 5 for j, g in enumerate(ug)}
fold = np.array([fold_of[g] for g in sids[tri]])
ti = np.where(te)[0]
yt = y[ti]
slow = np.array([rows[i]["cls"] in ("approval_timeout", "tool_timeout") for i in ti])
R = {"train": int(tr.sum()), "test": int(te.sum()), "test_pos": int(yt.sum())}
for kind in ("prior", "lr"):
    oof = np.zeros(len(tri))
    for f in range(5):
        a, b = tri[fold != f], np.where(fold == f)[0]
        oof[b] = fit_score(kind, a, tri[b])
    if kind == "prior":
        oof = oof + np.random.default_rng(1).random(len(oof)) * 1e-9
    thr, oofprec = thr_from_oof(oof, y[tri])
    res = {"thr": thr, "oof_prec_at_thr": oofprec}
    if thr is not None:
        pt = fit_score(kind, tri, ti)
        if kind == "prior":
            pt = pt + np.random.default_rng(2).random(len(pt)) * 1e-9
        fire = pt >= thr
        n = int(fire.sum()); h = int((fire & yt).sum())
        bs = []
        b = np.random.default_rng(3)
        for _ in range(500):
            ix = b.integers(0, len(ti), len(ti)); f2 = fire[ix]
            bs.append((f2 & yt[ix]).sum() / max(1, f2.sum()))
        res.update(fires=n, fire_rate=n / len(ti), hits=h, precision=h / max(1, n), prec_ci=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                   recall=h / yt.sum(), slow_recall=float((fire & slow).sum() / slow.sum()), slow_hits=int((fire & slow).sum()), slow_n=int(slow.sum()))
        pc = collections.Counter(rows[i]["cls"] for i, f in zip(ti, fire) if f and rows[i]["cls"])
        res["hit_classes"] = dict(pc)
    R[kind] = res
    print(kind, json.dumps(res))
out.write_text(json.dumps(R, indent=1))
