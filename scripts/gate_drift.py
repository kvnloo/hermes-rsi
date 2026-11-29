"""R2 follow-up: is the text signal ~0 everywhere, or does it exist in-train and die across the time cutoff?"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from rsi_sidecar import harness as H, labels as L
from rsi_sidecar.__main__ import turns_of

work = Path(sys.argv[1])
d = H.load(work, turns_of(work), L.load(work / "labels.json"))
tr, te = ~d.test, d.test
y = d.y
docs = np.array(["ASK " + t.ask[-600:] + " REPLY " + t.reply[-600:] + " TOOLS " + " ".join(t.tools[-30:]) for t in d.turns])
sids = np.array([t.sid for t in d.turns])
itr = np.where(tr)[0]
aucs = []
for a, b in GroupKFold(5).split(itr, groups=sids[itr]):
    v = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=3, max_features=150000, sublinear_tf=True)
    X = v.fit_transform(docs[itr[a]])
    p = LogisticRegression(C=1.0, max_iter=4000, class_weight="balanced").fit(X, y[itr[a]]).predict_proba(v.transform(docs[itr[b]]))[:, 1]
    aucs.append(float(roc_auc_score(y[itr[b]], p)))
print(json.dumps({"train_corr_rate": float(y[tr].mean()), "test_corr_rate": float(y[te].mean()),
                  "in_train_groupkfold_auc": aucs, "mean": float(np.mean(aucs))}, indent=1))
