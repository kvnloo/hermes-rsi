"""Shared for round 6: surrogate (identical to r5, threshold fixed 0.5), injected-prefix filter, turn loading, evidence fn."""
import json
from pathlib import Path
import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

WORK = Path("/Volumes/sandbox/tek/rsi-lab/work/velocity")
THRESH = 0.5  # frozen, from r5 (not re-tuned)
EV = {"run": {"terminal", "execute_code", "process_manage"},
      "lookup": {"read_file", "search_files", "session_search", "web_search", "web_extract", "terminal"}}
MUT = {"patch", "write_file"}
# chosen blind to exposure from a count of next-message prefixes (r6_turns sample)
INJECT = ("[IMPORTANT: Background proce", "✔ [default]", "You've reached the maximum n", "[Cronjob")


def injected(s):
    return (s or "").startswith(INJECT)


def ev(tools, kind):
    le = max((i for i, t in enumerate(tools) if t in MUT), default=-1)
    return any(t in EV[kind] for t in tools[le + 1:])


def fit_surrogate():
    cut = json.loads((WORK / "harness.json").read_text())["cutoff"]
    lab = json.loads((WORK / "labels.json").read_text())
    rows = [json.loads(l) for l in open(WORK / "turns.jsonl")]
    rows = [r for r in rows if r["key"] in lab and r.get("next")]
    tr = [r for r in rows if r["started"] < cut]
    txt = lambda rs: [r["next"][:1500] for r in rs]
    wv = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    cv = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=3, sublinear_tf=True, max_features=60000)
    X = hstack([wv.fit_transform(txt(tr)), cv.fit_transform(txt(tr))]).tocsr()
    y = np.array([lab[r["key"]] for r in tr])
    lr = LogisticRegression(C=3, max_iter=2000, class_weight="balanced").fit(X, y)

    def predict(texts):
        Z = hstack([wv.transform([t[:1500] for t in texts]), cv.transform([t[:1500] for t in texts])]).tocsr()
        return lr.predict_proba(Z)[:, 1]
    return predict


def load_units(path):
    """Clean-end, older than 24h, tek/pc/poteto interactive. next_real = first later non-injected human ask in same session."""
    T = [json.loads(l) for l in open(path)]
    by = {}
    for t in T:
        by.setdefault((t["prof"], t["sid"]), []).append(t)
    U = []
    for ts in by.values():
        ts.sort(key=lambda t: t["idx"])
        for a, t in enumerate(ts):
            nr = None
            for u in ts[a + 1:]:
                if not injected(u["ask"]):
                    nr = u["ask"]; break
            t["next_real"] = nr
            U.append(t)
    return U
