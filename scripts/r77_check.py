# score-blind instrument check: head extraction + train OOF scores (no te scored)
import sys, collections, json
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts")
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r73_run.py").read().split("\n")
exec("\n".join(src[:20]))
from sklearn.model_selection import GroupKFold
from r77_head import head
txt = [T.text(r) for r in tr]
sess = np.array([r["profile"] + r["sid"] for r in tr])
oof = np.zeros(len(tr))
for a, b in GroupKFold(5).split(txt, ytr, sess):
    v = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
    m = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(v.fit_transform([txt[i] for i in a]), ytr[a])
    oof[b] = m.predict_proba(v.transform([txt[i] for i in b]))[:, 1]
np.save(W / "r77_oof.npy", oof)
heads = [head(r) for r in tr]
term = [i for i, r in enumerate(tr) if r["tool"] == "terminal"]
c = collections.Counter(heads[i] for i in term)
print("train rows", len(tr), "terminal", len(term), "distinct heads", len(c), "top20 cover", sum(v for _, v in c.most_common(20)) / len(term))
print(c.most_common(30))
print("empty", c.get("<empty>", 0), "has command key share", np.mean(['"command"' in tr[i]["args"] for i in term]))
cut = np.quantile(oof, 0.90)
fire = oof >= cut
print("oof cut", cut, "fire", fire.mean(), "precision", ytr[fire].mean())
d = collections.defaultdict(lambda: [0, 0, 0])
for i in range(len(tr)):
    h = heads[i]
    d[h][0] += 1
    d[h][1] += fire[i]
    d[h][2] += fire[i] and ytr[i]
for f, k, v in sorted(((v[1], k, v) for k, v in d.items()), reverse=True)[:25]:
    print(k, "calls", v[0], "fires", v[1], "pos_fires", v[2], "prec", round(v[2] / max(1, v[1]), 3))
