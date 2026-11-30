"""r88: does "literal straight-line sleep total >= the call's time limit" predict tool_timeout? (r88_prereg.md)
Usage: r88_run.py check    -> 20 TRAIN parses, no outcome shown
       r88_run.py counts   -> test fires and positives, counted separately, never joined
       r88_run.py score    -> joined result (only if fires >= 40)"""
import gzip
import json
import pickle
import random
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar import toolfail as T  # noqa: E402

W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
DEFAULT_LIMIT = 180.0  # inferred from r68 median durations, not read from config
UNIT = {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}
LIT = re.compile(r"^(\d+(?:\.\d+)?)([smhd]?)$")
ANY_SLEEP = re.compile(r"(?<![\w.-])sleep[ \t]+(\d+(?:\.\d+)?)([smhd]?)(?![\w.])")
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_]\w*)\1([^\n]*)\n.*?(?:\n[ \t]*\2(?=\n|$)|\Z)", re.S)
QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", re.S)


def secs(tok):
    m = LIT.match(tok)
    return float(m.group(1)) * UNIT[m.group(2)] if m else None


def parse(cmd):
    """(stratum, seconds). Strata: straight | loop | cond | bg | var | hidden | none."""
    body = HEREDOC.sub(lambda m: " " + m.group(3) + "\n", cmd.replace("\\\n", " "))
    bare = QUOTED.sub(" Q ", body)
    bare = re.sub(r"(?m)(^|\s)#.*$", r"\1", bare)
    hidden = sum(float(a) * UNIT[u] for a, u in ANY_SLEEP.findall(cmd))
    sums, var, loop, cond = {}, False, 0, 0
    parts = re.split(r"(&&|\|\||;|\||\n|(?<![<>&])&(?![>&])|\(|\)|\{|\})", bare) + [""]
    prev = ""
    for seg, sep in zip(parts[::2], parts[1::2] + [""]):
        w = seg.split()
        inloop = loop > 0
        while w and (re.match(r"^[A-Za-z_]\w*=", w[0]) or w[0] in (
                "do", "done", "then", "else", "elif", "fi", "if", "while", "until", "for", "time", "!", "nohup", "setsid")):
            k = w[0]
            if k in ("while", "until", "for"):
                loop += 1
            elif k == "done":
                loop = max(0, loop - 1)
            elif k == "if":
                cond += 1
            elif k == "fi":
                cond = max(0, cond - 1)
            inloop = inloop or loop > 0
            if k == "for":
                w = []
            else:
                w = w[1:]
        before, prev = prev, sep
        cap = None
        if w and w[0] in ("timeout", "gtimeout"):
            w = w[1:]
            while w and w[0].startswith("-"):
                w = w[2:] if w[0] in ("-k", "-s", "--kill-after", "--signal") else w[1:]
            if not w:
                continue
            cap, w = secs(w[0]), w[1:]
        if not w or w[0] not in ("sleep", "/bin/sleep"):
            continue
        cut = next((j for j, x in enumerate(w) if re.match(r"^\d*[<>]|^&>", x)), len(w))
        vals = [secs(x) for x in w[1:cut]]
        if not vals or any(v is None for v in vals):
            var = True
            continue
        v = sum(vals)
        st = ("loop" if inloop else "cond" if cond or before == "||" else
              "bg" if sep == "&" or re.search(r"(?<![\w-])(nohup|setsid)(?![\w-])", seg) else "straight")
        sums[st] = sums.get(st, 0.0) + (min(v, cap) if cap else v)
    for st in ("straight", "loop", "cond", "bg"):
        if st in sums:
            return st, sums[st]
    if var:
        return "var", 0.0
    return ("hidden", hidden) if hidden else ("none", 0.0)


def call_info(full):
    """None if not parseable; else (background, limit, stratum, seconds)."""
    try:
        d = json.loads(full)
        cmd = str(d["command"])
    except Exception:
        return None
    try:
        lim = float(d.get("timeout") or DEFAULT_LIMIT)
    except Exception:
        lim = DEFAULT_LIMIT
    st, s = parse(cmd)
    return bool(d.get("background")) and str(d.get("background")).lower() != "false", lim, st, s


def load():
    sp = json.loads((W / "toolfail_split.json").read_text())
    rows = [json.loads(l) for l in gzip.open(W / "toolfail_rows.jsonl.gz", "rt")]
    rows = [r for r in rows if r["ts"] <= sp["until"]]
    full = {}
    for r in pickle.load(open(W / "r5_calls.pkl", "rb")):
        full.setdefault((r["profile"], r["sid"], r["cts"], r["tool"]), []).append(r["args"])
    miss = amb = 0
    for r in rows:
        if r["tool"] != "terminal":
            r["info"] = None
            continue
        c = [a for a in full.get((r["profile"], r["sid"], r["ts"], r["tool"]), []) if a[:500] == r["args"]]
        miss += not c
        amb += len(set(c)) > 1  # parallel calls sharing a 500-char prefix: not resolvable by this key
        r["info"] = call_info(c[0]) if len(set(c)) == 1 else None
    tr = [r for r in rows if r["started"] < sp["cutoff"]]
    te = [r for r in rows if r["started"] >= sp["cutoff"]]
    return tr, te, {"missing": miss, "ambiguous": amb}


def flag(r, strat="straight"):
    i = r["info"]
    return bool(i and not i[0] and i[2] == strat and i[3] >= i[1])


def under(r):
    i = r["info"]
    return bool(i and not i[0] and i[2] == "straight" and i[3] < i[1])


def main(mode):
    tr, te, join = load()
    if mode == "check":
        pool = [r for r in tr if r["tool"] == "terminal" and r["info"] and "sleep" in r["args"]]
        full = {}
        for r in pickle.load(open(W / "r5_calls.pkl", "rb")):
            full[(r["profile"], r["sid"], r["cts"], r["args"][:500])] = r["args"]
        for r in random.Random(88).sample(pool, 20):
            a = full[(r["profile"], r["sid"], r["ts"], r["args"])]
            d = json.loads(a)
            print("---", r["info"], "\n", d["command"][:500])
        return
    term = [r for r in te if r["tool"] == "terminal"]
    pos = [r for r in te if r["cls"] == "tool_timeout"]
    seen, first = set(), set()
    for r in sorted(pos, key=lambda r: r["ts"]):
        k = (r["profile"], r["sid"])
        if k not in seen:
            seen.add(k)
            first.add(id(r))
    fire = np.array([flag(r) for r in te])
    counts = {"test_calls": len(te), "terminal": len(term), "join": join,
              "terminal_unparsed": sum(r["info"] is None for r in term), "positives": len(pos),
              "first_positives": len(first), "fires": int(fire.sum()),
              "under_limit_sleep_calls": sum(under(r) for r in te),
              "secondary_fires": {s: sum(flag(r, s) for r in te) for s in ("loop", "cond", "bg", "hidden")}}
    if mode == "counts" or counts["fires"] < 40:
        print(json.dumps(counts, indent=1))
        if mode == "score":
            print("fires < 40: INCONCLUSIVE, not scored")
        return
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), max_features=200000, sublinear_tf=True, min_df=2)
    clf = LogisticRegression(C=3.0, max_iter=3000, class_weight="balanced").fit(
        vec.fit_transform([T.text(r) for r in tr]), [r["cls"] is not None for r in tr])
    p = clf.predict_proba(vec.transform([T.text(r) for r in te]))[:, 1]
    N = int(fire.sum())
    lr = np.zeros(len(te), bool)
    lr[np.argsort(-p, kind="stable")[:N]] = True
    y = np.array([r["cls"] == "tool_timeout" for r in te])
    f1 = np.array([id(r) in first for r in te])
    keys = [(r["profile"], r["sid"]) for r in te]
    groups = {}
    for i, k in enumerate(keys):
        groups.setdefault(k, []).append(i)
    g = [np.array(v) for v in groups.values()]

    def stats(f):
        return {"fires": int(f.sum()), "hits": int((f & y).sum()), "precision": float((f & y).sum() / max(1, f.sum())),
                "first_pos_hits": int((f & f1).sum()), "coverage_first_pos": float((f & f1).sum() / max(1, f1.sum())),
                "other_class_fires": sum(1 for r, x in zip(te, f) if x and r["cls"] not in (None, "tool_timeout"))}

    res = {**counts, "rule": stats(fire), "lr_same_n": stats(lr),
           "sleep_under_limit": stats(np.array([under(r) for r in te])),
           "secondary": {s: stats(np.array([flag(r, s) for r in te])) for s in ("loop", "cond", "bg", "hidden")}}
    rng = np.random.default_rng(88)
    boot = {"precision": [], "coverage": []}
    for _ in range(2000):
        ii = np.concatenate([g[j] for j in rng.integers(0, len(g), len(g))])
        boot["precision"].append((fire[ii] & y[ii]).sum() / max(1, fire[ii].sum()))
        boot["coverage"].append((fire[ii] & f1[ii]).sum() / max(1, f1[ii].sum()))
    res["rule_ci95"] = {k: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] for k, v in boot.items()}
    res["fire_sessions"] = len({k for k, x in zip(keys, fire) if x})
    pr, cv = res["rule"]["precision"], res["rule"]["coverage_first_pos"]
    res["verdict"] = "KEEP" if pr >= 0.70 and cv >= 0.10 else "DROP"
    print(json.dumps(res, indent=1))
    Path(__file__).with_name("r88_out.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
