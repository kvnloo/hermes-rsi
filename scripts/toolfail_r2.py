"""Round-2: do a few mined call-signature rules match the round-1 LR at the same nudge count?
Usage: python -I toolfail_r2.py <work_dir> <out_json>. Rules mined on train only; hyperparams tuned on the
last 20% of train sessions (never test)."""
import collections
import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import toolfail as T
from rsi_sidecar.harness import boot_ci

work, out = Path(sys.argv[1]), Path(sys.argv[2])
H = Path.home() / ".hermes/profiles"
rows = []
for p in ("tek", "poteto", "pc"):
    rows += T.extract(str(H / p / "state.db"), p)
sp = json.loads((work / "toolfail_split.json").read_text())
rows = [r for r in rows if r["ts"] <= sp["until"]]
rows.sort(key=lambda r: r["ts"])
cutoff = sp["cutoff"]
SLOW = {"approval_timeout", "tool_timeout"}


def sigs(r):
    """Hierarchical signatures, coarse -> specific. Paths/digits/quoted strings masked."""
    a = r["args"]
    try:
        d = json.loads(a)
        cmd = d.get("command") or d.get("code") or d.get("path") or " ".join(str(v) for v in d.values())
    except Exception:  # v2: args truncated at 500 chars -> regex the field out of the raw JSON
        m = re.search(r'"(?:command|code|path)"\s*:\s*"((?:[^"\\]|\\.)*)', a)
        cmd = m.group(1).replace("\\n", "\n").replace('\\"', '"') if m else a
    cmd = str(cmd)
    cmd = re.sub(r"^\s*(cd\s+\S+\s*(;|&&)\s*)+", "", cmd)  # v2: strip leading cd
    cmd = re.sub(r"'[^']*'|\"[^\"]*\"", "S", cmd)
    cmd = re.sub(r"/(?:[\w.~-]+/)*([\w.~-]+/[\w.~-]+|[\w.~-]+)", lambda m: "P/" + m.group(1), cmd)  # keep last 2 parts
    cmd = re.sub(r"\d+", "N", cmd)
    toks = cmd.split()
    t = r["tool"]
    out_ = [f"{t}|{r['source']}", f"{t}|{r['source']}|{' '.join(toks[:1])}",
            f"{t}|{r['source']}|{' '.join(toks[:2])}", f"{t}|{r['source']}|{' '.join(toks[:3])}",
            f"{t}|{r['source']}|{' '.join(toks[:5])}"]
    if "<<" in cmd:
        out_.append(f"{t}|heredoc")
    return out_


y = np.array([r["cls"] is not None for r in rows])
starts = np.array([r["started"] for r in rows])
test = starts >= cutoff
tr = ~test
seen, keep = set(), np.ones(len(rows), bool)
for i, r in enumerate(rows):
    if r["cls"] and test[i]:
        k = (r["profile"], r["sid"], r["cls"])
        if k in seen:
            keep[i] = False
        seen.add(k)
te = test & keep
# inner split of train by session start
tcut = np.quantile(starts[tr], 0.8)
fit = tr & (starts < tcut)
val = tr & (starts >= tcut)
S = [sigs(r) for r in rows]


def mine(mask, minsup, minprec):
    c = collections.defaultdict(lambda: [0, 0, collections.Counter()])
    for i in np.where(mask)[0]:
        for s in S[i]:
            c[s][1] += 1
            if y[i]:
                c[s][0] += 1; c[s][2][rows[i]["cls"]] += 1
    return {s: (v[0] / v[1], v[0], v[2].most_common(1)[0][0]) for s, v in c.items() if v[1] >= minsup and v[0] / v[1] >= minprec and v[0] >= 3}


def fire(rules, i):
    return max((rules[s][0] for s in S[i] if s in rules), default=0.0)


def score(rules, mask):
    return np.array([fire(rules, i) for i in np.where(mask)[0]])


def metrics(mask, fired, name):
    yy = y[mask]
    n = int(fired.sum()); hits = int((fired & yy).sum())
    slow = np.array([rows[i]["cls"] in SLOW for i in np.where(mask)[0]])
    return {"name": name, "fired": n, "fire_rate": n / len(yy), "recall": hits / max(1, yy.sum()),
            "recall_slow": int((fired & slow).sum()) / max(1, slow.sum()), "false_share": 1 - hits / max(1, n)}


# tune on val: maximise recall subject to fire rate <= 5%
best = None
for minsup, minprec in itertools.product((5, 10, 20, 40), (0.05, 0.1, 0.2, 0.35, 0.5)):
    rules = mine(fit, minsup, minprec)
    f = score(rules, val) > 0
    m = metrics(val, f, "val")
    ok = m["fire_rate"] <= 0.05
    print(f"tune sup={minsup} prec={minprec} rules={len(rules)} fire={m['fire_rate']:.3f} recall={m['recall']:.3f} false={m['false_share']:.3f} ok={ok}")
    if ok and (best is None or m["recall"] > best[0]):
        best = (m["recall"], minsup, minprec)
print("chosen", best)
_, minsup, minprec = best
rules = mine(tr, minsup, minprec)
ft = score(rules, te) > 0
rm = metrics(te, ft, "rules")
N = int(ft.sum())

# round-1 LR (unchanged) top-N on same test rows
txt = [T.text(r) for r in rows]
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
X = vec.fit_transform([t for t, m in zip(txt, tr) if m])
clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(X, y[tr])
p = clf.predict_proba(vec.transform([t for t, m in zip(txt, te) if m]))[:, 1]
flr = np.zeros(len(p), bool); flr[np.argsort(-p)[:N]] = True
lm = metrics(te, flr, f"LR top-{N}")
# boosted: union of LR top-N/2 and rules? keep simple: rules ∪ LR to the same total N is not tested.
yt = y[te]
idx = np.where(te)[0]
slowm = np.array([rows[i]["cls"] in SLOW for i in idx])
ci_r = boot_ci(lambda i: float((ft[i] & yt[i]).sum() / max(1, yt[i].sum())), len(yt))
ci_l = boot_ci(lambda i: float((flr[i] & yt[i]).sum() / max(1, yt[i].sum())), len(yt))
ci_rs = boot_ci(lambda i: float((ft[i] & slowm[i]).sum() / max(1, slowm[i].sum())), len(yt))
ci_ls = boot_ci(lambda i: float((flr[i] & slowm[i]).sum() / max(1, slowm[i].sum())), len(yt))
print(rm, ci_r, ci_rs); print(lm, ci_l, ci_ls)
dci = boot_ci(lambda i: float((ft[i] & yt[i]).sum() / max(1, yt[i].sum()) - (flr[i] & yt[i]).sum() / max(1, yt[i].sum())), len(yt))
dsl = boot_ci(lambda i: float((ft[i] & slowm[i]).sum() / max(1, slowm[i].sum()) - (flr[i] & slowm[i]).sum() / max(1, slowm[i].sum())), len(yt))
print("paired diff recall rules-LR", dci, "slow", dsl)
# per class
pc = collections.defaultdict(lambda: [0, 0, 0])
for j, i in enumerate(idx):
    c = rows[i]["cls"]
    if c:
        pc[c][0] += 1; pc[c][1] += int(ft[j]); pc[c][2] += int(flr[j])
print("per class (test_n, rules_hit, LR_hit)", dict(pc))
# top rules (signature -> class, train precision) for PROPOSALS
top = sorted(rules.items(), key=lambda kv: -kv[1][1])[:25]
print("top rules by train hits:")
for s, (pr, h, c) in top:
    print(f"  {h:4d} prec={pr:.2f} {c:20s} {s}")
# duration: does tool message timestamp give call->result latency?
out.write_text(json.dumps({"params": {"minsup": minsup, "minprec": minprec}, "N": N, "rules": rm, "lr": lm,
                           "ci_recall_rules": ci_r, "ci_recall_lr": ci_l, "ci_slow_rules": ci_rs, "ci_slow_lr": ci_ls,
                           "per_class": dict(pc), "diff_ci": dci, "diff_slow_ci": dsl, "n_rules": len(rules),
                           "top_rules": [[s, pr, h, c] for s, (pr, h, c) in top]}, indent=1))
