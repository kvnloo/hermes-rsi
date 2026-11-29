"""Round 5 checks: sample flagged/unflagged next msgs (tek), count steer rows in eligible turns, censored-as-non-event sensitivity.
usage: python -I r5_checks.py <turns.jsonl> <work dir>   (refits the same surrogate as r5_redirect.py)"""
import json, random, sqlite3, sys
from pathlib import Path
import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

work = Path(sys.argv[2])
cut = json.loads((work / "harness.json").read_text())["cutoff"]
lab = json.loads((work / "labels.json").read_text())
rows = [r for r in map(json.loads, open(work / "turns.jsonl")) if r["key"] in lab and r.get("next")]
tr = [r for r in rows if r["started"] < cut]
txt = lambda rs: [r["next"][:1500] for r in rs]
wv = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
cv = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=3, sublinear_tf=True, max_features=60000)
X = hstack([wv.fit_transform(txt(tr)), cv.fit_transform(txt(tr))]).tocsr()
lr = LogisticRegression(C=3, max_iter=2000, class_weight="balanced").fit(X, np.array([lab[r["key"]] for r in tr]))
T = [t for t in map(json.loads, open(sys.argv[1])) if t["clean"] and any(x in {"patch", "write_file"} for x in t["tools"]) and t["end"] < t["tmax"] - 86400 and t["prof"] == "tek"]
nx = [t for t in T if t["next"] is not None]
p = lr.predict_proba(hstack([wv.transform(txt(nx)), cv.transform(txt(nx))]).tocsr())[:, 1]
random.seed(1)
fl = [t["next"][:160].replace("\n", " ") for t, q in zip(nx, p) if q >= .5]
un = [t["next"][:160].replace("\n", " ") for t, q in zip(nx, p) if q < .5]
print("FLAGGED", len(fl)); [print(" +", s) for s in random.sample(fl, 15)]
print("UNFLAGGED", len(un)); [print(" -", s) for s in random.sample(un, 15)]
# steer rows inside eligible turns
c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/tek/state.db?mode=ro", uri=True)
n = 0
for t in T:
    k = c.execute("select count(*) from messages where session_id=? and active=1 and display_kind='steer' and timestamp>? and timestamp<=?", (t["sid"], t["end"] - 1e9, t["end"])).fetchone()[0]
    # exact turn bounds are not stored; approximate: steer rows between the human msg and the turn end
n_all = len(T)
st = 0
for t in T:
    ms = c.execute("select role, display_kind, timestamp from messages where session_id=? and active=1 order by id", (t["sid"],)).fetchall()
    hs = [i for i, m in enumerate(ms) if m[0] == "user" and not (m[1] or "")]
    if t["idx"] < len(hs):
        i = hs[t["idx"]]; j = hs[t["idx"] + 1] if t["idx"] + 1 < len(hs) else len(ms)
        st += any(m[1] == "steer" for m in ms[i + 1:j])
print("eligible tek turns", n_all, "with steer row inside", st)
# censored-as-non-event sensitivity
red = {id(t): int(q >= .5) for t, q in zip(nx, p)}
EV = {"terminal", "execute_code", "process_manage"}
def miss(t):
    le = max((i for i, x in enumerate(t["tools"]) if x in {"patch", "write_file"}), default=-1)
    return not any(x in EV for x in t["tools"][le + 1:])
for name, S in (("with_next", nx), ("censored_as_nonevent", T)):
    a = [red.get(id(t), 0) for t in S if miss(t)]; b = [red.get(id(t), 0) for t in S if not miss(t)]
    print(name, "n", len(S), "miss rate", round(sum(a) / len(a), 3), len(a), "present rate", round(sum(b) / len(b), 3), len(b), "crude RD", round(sum(a) / len(a) - sum(b) / len(b), 3))
