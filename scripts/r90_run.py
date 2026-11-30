"""r90: headroom sleep rule (r90_prereg.md). Usage: python -I -B r90_run.py check|train|counts|score"""
import json
import random
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r88_run as R  # noqa: E402

GRID = (0.5, 0.6, 0.7, 0.8, 0.9)
KEYWORDS = ("do", "done", "then", "else", "elif", "fi", "if", "while", "until", "for", "time", "!", "nohup", "setsid", "esac")


def later_command(cmd):
    """True if a non-sleep command segment follows the last `sleep` segment (quotes/heredocs/comments removed)."""
    body = R.HEREDOC.sub(lambda m: " " + m.group(3) + "\n", cmd.replace("\\\n", " "))
    bare = re.sub(r"(?m)(^|\s)#.*$", r"\1", R.QUOTED.sub(" Q ", body))
    later = seen = False
    for seg in re.split(r"&&|\|\||;|\||\n|(?<![<>&])&(?![>&])|\(|\)|\{|\}", bare):
        w = seg.split()
        while w and (re.match(r"^[A-Za-z_]\w*=", w[0]) or w[0] in KEYWORDS):
            w = [] if w[0] == "for" else w[1:]
        if w and w[0] in ("timeout", "gtimeout"):
            w = [x for x in w[1:] if not x.startswith("-") and R.secs(x) is None]
        if not w or re.match(r"^\d*[<>]", w[0]):
            continue
        if w[0] in ("sleep", "/bin/sleep"):
            seen, later = True, False
        elif seen:
            later = True
    return later


def load():
    tr, te, join = R.load()
    full = {}
    for r in R.pickle.load(open(R.W / "r5_calls.pkl", "rb")):
        full.setdefault((r["profile"], r["sid"], r["cts"], r["args"][:500]), r["args"])
    for r in tr + te:
        i = r["info"]
        r["ratio"] = None  # foreground straight sleep with a later command: sum / limit
        r["cmd"] = None
        if i and not i[0] and i[2] == "straight":
            r["cmd"] = str(json.loads(full[(r["profile"], r["sid"], r["ts"], r["args"])])["command"])
            if later_command(r["cmd"]):
                r["ratio"] = i[3] / i[1]
    return tr, te, join


def fires(rows, f):
    return np.array([r["ratio"] is not None and r["ratio"] >= f for r in rows])


def first_positive(rows):
    seen, out = set(), np.zeros(len(rows), bool)
    for i in sorted(range(len(rows)), key=lambda i: rows[i]["ts"]):
        r = rows[i]
        k = (r["profile"], r["sid"])
        if r["cls"] == "tool_timeout" and k not in seen:
            seen.add(k)
            out[i] = True
    return out


def pick(tr, te):
    """Train-only choice of f; the only test quantity used is the terminal-call count."""
    scale = sum(r["tool"] == "terminal" for r in te) / sum(r["tool"] == "terminal" for r in tr)
    y = np.array([r["cls"] == "tool_timeout" for r in tr])
    table = []
    for f in GRID:
        x = fires(tr, f)
        table.append({"f": f, "train_fires": int(x.sum()), "train_hits": int((x & y).sum()),
                      "train_precision": float((x & y).sum() / max(1, x.sum())),
                      "expected_test_fires": float(x.sum() * scale)})
    ok = [t for t in table if t["expected_test_fires"] >= 40]
    best = max(ok, key=lambda t: (t["train_precision"], t["f"])) if ok else table[0]
    base = fires(tr, 0.0)
    info = {"grid": table, "chosen_f": best["f"], "any_eligible": bool(ok),
            "train_all_later_sleeps": [int(base.sum()), int((base & y).sum())],
            "train_terminal_timeout_rate": float(y.sum() / sum(r["tool"] == "terminal" for r in tr))}
    return best["f"], info


def main(mode):
    tr, te, join = load()
    if mode == "check":
        for name, pool in (("LATER", [r for r in tr if r["ratio"] is not None]),
                           ("NOLATER", [r for r in tr if r["cmd"] is not None and r["ratio"] is None])):
            print("=====", name, len(pool))
            for r in random.Random(90).sample(pool, min(10, len(pool))):
                c = r["cmd"]
                print("---", c if len(c) < 400 else c[:200] + " [...] " + c[-200:])
        return
    f, tinfo = pick(tr, te)
    if mode == "train":
        print(json.dumps(tinfo, indent=1))
        (HERE / "r90_train.json").write_text(json.dumps(tinfo, indent=1))
        return
    fire = fires(te, f)
    y = np.array([r["cls"] == "tool_timeout" for r in te])
    f1 = first_positive(te)
    counts = {"f": f, "test_calls": len(te), "join": join, "positives": int(y.sum()),
              "first_positives": int(f1.sum()), "fires": int(fire.sum()),
              "later_sleep_calls": int(fires(te, 0.0).sum())}
    if mode == "counts" or counts["fires"] < 40:
        print(json.dumps(counts, indent=1))
        (HERE / "r90_counts.json").write_text(json.dumps(counts, indent=1))
        if mode == "score":
            print("fires < 40: INCONCLUSIVE, not scored")
        return
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
    clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(
        vec.fit_transform([R.T.text(r) for r in tr]), [r["cls"] is not None for r in tr])
    p = clf.predict_proba(vec.transform([R.T.text(r) for r in te]))[:, 1]
    lr = np.zeros(len(te), bool)
    lr[np.argsort(-p, kind="stable")[:int(fire.sum())]] = True

    def stats(x):
        return {"fires": int(x.sum()), "hits": int((x & y).sum()), "precision": float((x & y).sum() / max(1, x.sum())),
                "first_pos_hits": int((x & f1).sum()), "coverage_first_pos": float((x & f1).sum() / max(1, f1.sum()))}

    res = {**counts, "rule": stats(fire), "lr_same_n": stats(lr), "all_later_sleeps": stats(fires(te, 0.0))}
    groups = {}
    for i, r in enumerate(te):
        groups.setdefault((r["profile"], r["sid"]), []).append(i)
    g = [np.array(v) for v in groups.values()]
    rng = np.random.default_rng(90)
    boot = {"precision": [], "coverage": []}
    for _ in range(2000):
        ii = np.concatenate([g[j] for j in rng.integers(0, len(g), len(g))])
        boot["precision"].append((fire[ii] & y[ii]).sum() / max(1, fire[ii].sum()))
        boot["coverage"].append((fire[ii] & f1[ii]).sum() / max(1, f1[ii].sum()))
    res["rule_ci95"] = {k: [float(np.percentile(v, q)) for q in (2.5, 97.5)] for k, v in boot.items()}
    res["fire_sessions"] = len({(r["profile"], r["sid"]) for r, x in zip(te, fire) if x})
    ok = res["rule"]["precision"] >= 0.70 and res["rule"]["coverage_first_pos"] >= 0.10
    res["verdict"] = "KEEP" if ok else "DROP"
    print(json.dumps(res, indent=1))
    (HERE / "r90_out.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
