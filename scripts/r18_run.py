"""r18: are kanban approval timeouts a function of WHEN (guardian availability) rather than WHAT (command content)?
Mechanism read (approval.py _smart_gate/_smart_verdict): guardian LLM errors, empty answers and timeouts return 'escalate',
which for a kanban worker with an owner notifier parks the call in a human prompt until approvals.timeout (600 s).
So a timeout = genuine ESCALATE (content) OR guardian failure (time). Verdicts are logged at DEBUG only: not recoverable.
PREREG (committed before any number is printed):
 Population: tool=terminal, source=kanban, detector-flagged (tools.approval_detection.detect_dangerous_command), window
   ts <= toolfail_split.json 'until' (whole window; clustering test is not a predictor so no train/test fit). Needs >=30 timeouts.
 Unit: 1-hour bin of call ts. Stat S = sum over bins of (timeouts in bin)^2. Top5 = share of timeouts in the 5 busiest bins.
 Null N1: permute timeout labels among flagged calls within same detector description (content-only world), 5000 perms.
 Null N2: same, within (description, UTC day) (kills day-level drift; asks for hour-level intermittency).
 Claim "time effect" (guardian-availability hypothesis) if, for N1 AND N2: one-sided p(S >= obs) < 0.01 and obs Top5 >= 1.5x null mean Top5.
 Else DROP (no time effect beyond content). Also report (descriptive): sessions per burst bin (>=3 timeouts), and
 timeout rate of flagged calls inside burst bins vs outside (bins defined by the timeouts, so biased; null recomputed same way).
 python -I r18_run.py <work>
"""
import collections, json, sqlite3, sys, datetime, multiprocessing as mp
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
sys.path.insert(1, "/Users/kvn/.hermes/hermes-agent")
from rsi_sidecar import toolfail as T
from tools.approval_detection import detect_dangerous_command as det

work = Path(sys.argv[1])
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
rows = [r for r in rows if r["ts"] <= sp["until"] and r["source"] == "kanban" and r["tool"] == "terminal"]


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
fl = []
for r, c in zip(rows, cmds):
    d = ds.get(c) if c else None
    if d:
        r["desc"] = d
        r["to"] = r["cls"] == "approval_timeout"
        fl.append(r)
n = len(fl)
y = np.array([r["to"] for r in fl])
hour = np.array([int(r["ts"] // 3600) for r in fl])
day = np.array([int(r["ts"] // 86400) for r in fl])
desc = [r["desc"] for r in fl]
print("flagged kanban calls", n, "timeouts", int(y.sum()), "hours", len(set(hour)), "days", len(set(day)))
if y.sum() < 30:
    print("GATE FAIL <30 timeouts")
    sys.exit(0)
uh, hi = np.unique(hour, return_inverse=True)
H_ = len(uh)


def stats(lab):
    t = np.bincount(hi, weights=lab, minlength=H_)
    k = np.bincount(hi, minlength=H_)
    S = float((t ** 2).sum())
    top5 = float(np.sort(t)[-5:].sum() / max(lab.sum(), 1))
    b = t >= 3
    rb = float(t[b].sum() / max(k[b].sum(), 1)) if b.any() else 0.0
    return S, top5, rb


def strata(keys):
    g = collections.defaultdict(list)
    for i, k in enumerate(keys):
        g[k].append(i)
    return [np.array(v) for v in g.values()]


rng = np.random.default_rng(0)
obs = stats(y.astype(float))
print("obs S %.0f top5 %.3f burst-bin timeout rate %.3f" % obs)
res = {"n": n, "timeouts": int(y.sum()), "obs": obs}
for name, keys in (("N1 desc", desc), ("N2 desc+day", list(zip(desc, day)))):
    st = strata(keys)
    out = []
    for _ in range(5000):
        lab = y.astype(float).copy()
        for ix in st:
            lab[ix] = lab[rng.permutation(ix)]
        out.append(stats(lab))
    o = np.array(out)
    p = [float((o[:, i] >= obs[i]).mean()) for i in range(3)]
    res[name] = {"null_mean": o.mean(0).tolist(), "p": p, "top5_ratio": obs[1] / o[:, 1].mean()}
    print(name, "null mean S %.0f top5 %.3f burst-rate %.3f" % tuple(o.mean(0)), "p(S,top5,burst)", p, "top5 ratio %.2f" % res[name]["top5_ratio"])
t = np.bincount(hi, weights=y, minlength=H_)
print("burst bins (>=3 timeouts):")
for j in np.argsort(-t)[:10]:
    if t[j] < 3:
        break
    ix = hi == j
    ses = {fl[i]["sid"] for i in np.where(ix & y)[0]}
    print(datetime.datetime.utcfromtimestamp(uh[j] * 3600).strftime("%m-%d %H"), "timeouts", int(t[j]), "flagged calls", int(ix.sum()),
          "sessions w/ timeout", len(ses), "other flagged calls clean", sum(1 for i in np.where(ix & ~y)[0] if fl[i]["cls"] is None))
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r18_out.json").write_text(json.dumps(res, indent=1))
