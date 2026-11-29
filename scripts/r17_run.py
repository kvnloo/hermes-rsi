"""r17: what separates approval-timed-out kanban+subagent terminal calls from passing ones? Hermes detector + in-session state.
PREREG (written before any test numbers; gate stage is TRAIN ONLY):
 Population: tool=terminal, source in {kanban, subagent}, frozen toolfail_split.json, test = session started >= cutoff.
 Label: cls == approval_timeout. Base rate = test timeouts / test calls.
 Gate (train only, no test touched): detector fire (tools.approval_detection.detect_dangerous_command on full command)
   must hold >= 80% of train timeouts, else detector is not the lever (stop, report).
 Hypothesis: among detector-fired calls, a state rule mined on train (key already seen in session / first flagged call
   of session / detector description key) gives test precision on timeouts >= 3x base at recall >= 0.5, hits >= 30,
   session-cluster bootstrap CI of (precision - base) > 0. Claim is "predicts timeouts", not "predicts prompts" (P5 not live).
 python -I r17_run.py <work> <out_json> [--test]
"""
import collections, json, sqlite3, sys, multiprocessing as mp
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
sys.path.insert(1, "/Users/kvn/.hermes/hermes-agent")
from rsi_sidecar import toolfail as T
from tools.approval_detection import detect_dangerous_command as det

work, out = Path(sys.argv[1]), Path(sys.argv[2])
do_test = "--test" in sys.argv
H = Path.home() / ".hermes/profiles"
rows = []
for p in ("tek", "poteto", "pc"):
    db = str(H / p / "state.db")
    rs = T.extract(db, p)
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    fa = {}
    for tcs, in c.execute("select tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                f = tc.get("function", {})
                fa[tc.get("id") or tc.get("call_id")] = f.get("arguments") or ""
        except Exception:
            pass
    for r in rs:
        r["full"] = fa.get(r["tcid"], r["args"])
    rows += rs
sp = json.loads((work / "toolfail_split.json").read_text())
rows = [r for r in rows if r["ts"] <= sp["until"] and r["source"] in ("kanban", "subagent") and r["tool"] == "terminal"]
rows.sort(key=lambda r: (r["profile"], r["sid"], r["ts"]))
cut = sp["cutoff"]


def cmd(r):
    try:
        a = json.loads(r["full"])
        return a.get("command") if isinstance(a, dict) else None
    except Exception:
        return None


def _det(c):
    try:
        res = det(c)
    except Exception:
        return None
    return res[1] if res and res[0] else None


cmds = [cmd(r) for r in rows]
uniq = sorted({c for c in cmds if c})
with mp.get_context("fork").Pool(8) as pool:
    ds = dict(zip(uniq, pool.map(_det, uniq, chunksize=40)))
for r, c in zip(rows, cmds):
    r["desc"] = ds.get(c) if c else None
    r["to"] = r["cls"] == "approval_timeout"
    r["test"] = r["started"] >= cut
tr = [r for r in rows if not r["test"]]
print("calls train", len(tr), "timeouts", sum(r["to"] for r in tr), "detector fire", sum(bool(r["desc"]) for r in tr))
tt = [r for r in tr if r["to"]]
print("train timeouts with detector fire", sum(bool(r["desc"]) for r in tt), "/", len(tt))
print("desc x timeout (train) [fires, timeouts]:")
dc = collections.defaultdict(lambda: [0, 0])
for r in tr:
    k = (r["source"], (r["desc"] or "NONE")[:60])
    dc[k][0] += 1
    dc[k][1] += r["to"]
for k, v in sorted(dc.items(), key=lambda kv: -kv[1][1])[:20]:
    print(k, v, round(v[1] / v[0], 3))

# in-session state, computed on all rows in order (uses only earlier calls in the same session)
cur, seen_desc, prev_flag_to, nflag = None, None, None, 0
for r in rows:
    s = (r["profile"], r["sid"])
    if s != cur:
        cur, seen_desc, nflag = s, collections.Counter(), 0
    r["st_first"] = r["desc"] is not None and nflag == 0
    r["st_prior_same_pass"] = r["desc"] is not None and seen_desc[(r["desc"], "pass")] > 0
    r["st_prior_same_to"] = r["desc"] is not None and seen_desc[(r["desc"], "to")] > 0
    if r["desc"]:
        nflag += 1
        seen_desc[(r["desc"], "to" if r["to"] else "pass")] += 1
fl = [r for r in tr if r["desc"]]
for f in ("st_first", "st_prior_same_pass", "st_prior_same_to"):
    a = [r for r in fl if r[f]]
    b = [r for r in fl if not r[f]]
    print("train", f, "true: n %d to %d (%.3f) | false: n %d to %d (%.3f)" % (
        len(a), sum(r["to"] for r in a), sum(r["to"] for r in a) / max(len(a), 1),
        len(b), sum(r["to"] for r in b), sum(r["to"] for r in b) / max(len(b), 1)))
if not do_test:
    sys.exit(0)

# ---- test stage: rules fixed from train table above (mining is automatic: desc keys with train precision >= 3x train base, n>=10)
base_tr = sum(r["to"] for r in tr) / len(tr)
good = {k for k, v in ((k[1], v) for k, v in dc.items()) if False}
dk = collections.defaultdict(lambda: [0, 0])
for r in tr:
    if r["desc"]:
        dk[r["desc"]][0] += 1
        dk[r["desc"]][1] += r["to"]
good = {k for k, v in dk.items() if v[0] >= 10 and v[1] / v[0] >= 3 * base_tr}
print("train base", round(base_tr, 4), "good desc keys", good)
te = [r for r in rows if r["test"]]
base = sum(r["to"] for r in te) / len(te)
yy = np.array([r["to"] for r in te])
keys = [(r["profile"], r["sid"]) for r in te]
um = {k: j for j, k in enumerate(dict.fromkeys(keys))}
g = np.array([um[k] for k in keys]); G = g.max() + 1
rng = np.random.default_rng(0)
R = {"test_calls": len(te), "timeouts": int(yy.sum()), "base": base}
arms = {
    "detector": np.array([bool(r["desc"]) for r in te]),
    "desc_good": np.array([r["desc"] in good for r in te]),
    "detector&first": np.array([bool(r["st_first"]) for r in te]),
    "detector&!prior_pass": np.array([bool(r["desc"]) and not r["st_prior_same_pass"] for r in te]),
    "detector&prior_to": np.array([bool(r["st_prior_same_to"]) for r in te]),
    "desc_good&!prior_pass": np.array([r["desc"] in good and not r["st_prior_same_pass"] for r in te]),
}
for name, m in arms.items():
    n, h = int(m.sum()), int((m & yy).sum())
    d = []
    for _ in range(2000):
        w = np.bincount(rng.integers(0, G, G), minlength=G)[g]
        d.append(((m & yy) * w).sum() / max((m * w).sum(), 1) - (yy * w).sum() / w.sum())
    R[name] = {"fires": n, "hits": h, "prec": h / max(n, 1), "recall": h / max(yy.sum(), 1), "lift": h / max(n, 1) / base,
               "prec_minus_base_CI": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]}
    print(name, json.dumps(R[name]))
out.write_text(json.dumps(R, indent=1))

# ---- POST HOC (advisor-requested, not prereg) ----
fire = arms["detector"]
pp = np.array([bool(r["st_prior_same_pass"]) for r in te])
a, b = fire & ~pp, fire & pp
ds = []
for _ in range(2000):
    w = np.bincount(rng.integers(0, G, G), minlength=G)[g]
    ds.append(((a & yy) * w).sum() / max((a * w).sum(), 1) - ((b & yy) * w).sum() / max((b * w).sum(), 1))
print("POSTHOC !prior_pass vs prior_pass among fires: n %d/%d to %.4f vs %.4f diff CI %s" % (
    a.sum(), b.sum(), (a & yy).sum() / a.sum(), (b & yy).sum() / b.sum(), [round(float(np.percentile(ds, 2.5)), 4), round(float(np.percentile(ds, 97.5)), 4)]))
oc = collections.defaultdict(lambda: [0, 0, 0])
for r in te:
    if r["desc"]:
        k = (r["source"], r["desc"][:45])
        oc[k][0 if r["cls"] is None else (1 if r["to"] else 2)] += 1
tot = [0, 0, 0]
for k, v in oc.items():
    for i in range(3):
        tot[i] += v[i]
print("POSTHOC test detector-fire outcomes [clean, timeout, other-class] total", tot)
for src in ("kanban", "subagent"):
    t = [sum(v[i] for k, v in oc.items() if k[0] == src) for i in range(3)]
    print(" ", src, t)
for k, v in sorted(oc.items(), key=lambda kv: -kv[1][1])[:10]:
    print(" ", k, v)
print("POSTHOC test timeouts total", int(yy.sum()), "without detector fire", int((yy & ~fire).sum()))
