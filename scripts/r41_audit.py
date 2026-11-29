"""r41: audit observer N211 months TSV. usage: python -I r41_audit.py <tsv> <work dir> <out.json>"""
import csv, json, re, sys, math
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from scipy.sparse import hstack

tsv, work, outp = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
rows = list(csv.DictReader(open(tsv), delimiter="\t"))
norm = lambda s: re.sub(r"\s+", " ", s.strip().lower())
INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
seen, clean, cats = set(), [], {"injection": 0, "duplicate": 0, "clean": 0}
for r in rows:
    t = r["text"]
    if INJ.match(t):
        cats["injection"] += 1; continue
    k = norm(t)
    if k in seen:
        cats["duplicate"] += 1; continue
    seen.add(k); cats["clean"] += 1; clean.append(t)
n = len(rows); p = cats["clean"] / n
z = 1.96; c = (p + z*z/(2*n)) / (1 + z*z/n); h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
out = {"n": n, "cats": cats, "clean_share": p, "wilson": [c-h, c+h], "sessions": len({r["session_id"] for r in rows}),
       "sources": {s: sum(r["source"] == s for r in rows) for s in {r["source"] for r in rows}}}
lab = json.load(open(work / "labels.json"))
tr = [json.loads(l) for l in open(work / "turns.jsonl")]
tr = [x for x in tr if x["key"] in lab and x.get("next")]
y = np.array([lab[x["key"]] for x in tr])
N = lambda ts: [t[:1500] for t in ts]
wv = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
cv = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=3, sublinear_tf=True, max_features=60000)
tx = N([x["next"] for x in tr])
m = LogisticRegression(C=3, max_iter=2000, class_weight="balanced").fit(hstack([wv.fit_transform(tx), cv.fit_transform(tx)]).tocsr(), y)
cx = N(clean)
pr = m.predict_proba(hstack([wv.transform(cx), cv.transform(cx)]).tocsr())[:, 1]
out["surrogate"] = {"train_n": len(tr), "train_pos_rate": float(y.mean()), "clean_flag_rate_at_0.5": float((pr >= .5).mean()),
                    "clean_n": len(clean)}
json.dump(out, open(outp, "w"), indent=1); print(json.dumps(out, indent=1))
