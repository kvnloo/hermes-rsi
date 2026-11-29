"""Round-3: is the call that RECOVERS from a block predictable from the failure class?
Usage: python -I recovery_r3.py <work_dir> <out_json> [--show]
Unit: first-in-session test failures (same split/filters as r1/r2). K=5 next calls, strictly after the result message.
Buckets: same-sig retry succeeded / different-sig succeeded / no success. Templates mined only from 'diff' train recoveries.
Metric: share of test diff recoveries whose template is in the top-3 (class-keyed) vs top-3 (tool|source-keyed baseline)."""
import collections, json, re, sqlite3, sys, random
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import toolfail as T
work, out = Path(sys.argv[1]), Path(sys.argv[2])
SHOW = "--show" in sys.argv
K = 5
H = Path.home() / ".hermes/profiles"
sp = json.loads((work / "toolfail_split.json").read_text())


def sigs(tool, source, a):  # r2 v2 signature; levels: 0 tool|src, 1..4: first 1,2,3,5 tokens
    try:
        d = json.loads(a)
        cmd = d.get("command") or d.get("code") or d.get("path") or " ".join(str(v) for v in d.values())
    except Exception:
        m = re.search(r'"(?:command|code|path)"\s*:\s*"((?:[^"\\]|\\.)*)', a)
        cmd = m.group(1).replace("\\n", "\n").replace('\\"', '"') if m else a
    cmd = str(cmd)
    cmd = re.sub(r"^\s*(cd\s+\S+\s*(;|&&)\s*)+", "", cmd)
    cmd = re.sub(r"'[^']*'|\"[^\"]*\"", "S", cmd)
    cmd = re.sub(r"/(?:[\w.~-]+/)*([\w.~-]+/[\w.~-]+|[\w.~-]+)", lambda m: "P/" + m.group(1), cmd)
    cmd = re.sub(r"\d+", "N", cmd)
    toks = cmd.split()
    return [f"{tool}|{source}"] + [f"{tool}|{source}|{' '.join(toks[:n])}" for n in (1, 2, 3, 5)]


def anyerr(content):
    if not content:
        return False
    try:
        d = json.loads(content)
    except Exception:
        return content.lstrip().startswith(("BLOCKED", "[unresolved]", "[live-", "[disk]", "Error", "Refusing"))
    if isinstance(d, dict):
        if d.get("error"):
            return True
        ec = d.get("exit_code")
        if isinstance(ec, int) and ec != 0:
            return True
    return False


def load(profile):
    c = sqlite3.connect(f"file:{H / profile / 'state.db'}?mode=ro", uri=True)
    src = {s: (so, st or 0) for s, so, st in c.execute("select id, source, started_at from sessions")}
    calls = {}
    for mid, sid, ts, tcs in c.execute("select id, session_id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                f = tc.get("function", {})
                calls[tc.get("id") or tc.get("call_id")] = (mid, sid, ts, f.get("name", ""), (f.get("arguments") or "")[:500])
        except Exception:
            continue
    ev = collections.defaultdict(list)
    for rid, tcid, ts, content in c.execute("select id, tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1"):
        if tcid not in calls:
            continue
        mid, sid, cts, name, args = calls[tcid]
        so, st = src.get(sid, ("?", 0))
        ev[(profile, sid)].append(dict(profile=profile, sid=sid, cmid=mid, rid=rid, cts=cts, rts=ts, tool=name, source=so,
                                       started=st, args=args, cls=T.classify(content), err=anyerr(content),
                                       sig=sigs(name, so, args)))
    return ev


sessions = {}
for p in ("tek", "poteto", "pc"):
    sessions.update(load(p))
for k in sessions:
    sessions[k].sort(key=lambda e: e["rid"])
cutoff = sp["cutoff"]


def recov(seq, i):
    f = seq[i]
    nxt = [e for e in seq[i + 1:] if e["cmid"] > f["rid"]][:K]  # assistant msg strictly after the result was seen
    for e in nxt:
        if not e["err"]:
            return ("same" if e["sig"][3] == f["sig"][3] and e["tool"] == f["tool"] else "diff"), e
    return "none", None


rec = []
for (p, sid), seq in sessions.items():
    seen = set()
    for i, e in enumerate(seq):
        if not e["cls"] or e["cts"] > sp["until"]:
            continue
        test = e["started"] >= cutoff
        if test and e["cls"] in seen:
            continue
        if test:
            seen.add(e["cls"])
        b, r = recov(seq, i)
        rec.append(dict(f=e, bucket=b, r=r, test=test))
tr = [x for x in rec if not x["test"]]
te = [x for x in rec if x["test"]]
print("train fails", len(tr), "test fails", len(te))
LV = 2  # template = tool|source|first 2 masked tokens
tmpl = lambda e: e["sig"][LV]
res = {"buckets": {}}
for name, part in (("train", tr), ("test", te)):
    d = collections.defaultdict(collections.Counter)
    for x in part:
        d[x["f"]["cls"]][x["bucket"]] += 1
    res["buckets"][name] = {k: dict(v) for k, v in d.items()}
    print(name)
    for k, v in sorted(d.items(), key=lambda kv: -sum(kv[1].values())):
        print(f"  {k:22s}", dict(v))
cls_t = collections.defaultdict(collections.Counter)
for x in tr:
    if x["bucket"] == "diff":
        cls_t[x["f"]["cls"]][tmpl(x["r"])] += 1
base_t = collections.defaultdict(collections.Counter)
for seq in sessions.values():
    for e in seq:
        if e["started"] < cutoff and not e["err"]:
            base_t[f"{e['tool']}|{e['source']}"][tmpl(e)] += 1
top3c = {c: [t for t, _ in v.most_common(3)] for c, v in cls_t.items()}
top3b = {k: [t for t, _ in v.most_common(3)] for k, v in base_t.items()}
trn = {c: sum(v.values()) for c, v in cls_t.items()}
tdiff = [x for x in te if x["bucket"] == "diff"]


def hit(x, mode):
    f = x["f"]
    L = top3c.get(f["cls"], []) if mode == "cls" else top3b.get(f"{f['tool']}|{f['source']}", [])
    return tmpl(x["r"]) in L


hc = np.array([hit(x, "cls") for x in tdiff])
hb = np.array([hit(x, "base") for x in tdiff])
keys = [(x["f"]["profile"], x["f"]["sid"]) for x in tdiff]
ukeys = sorted(set(keys))
bysid = {k: np.array([i for i, kk in enumerate(keys) if kk == k]) for k in ukeys}
rng = random.Random(0)


def pb(mask):
    ds = []
    for _ in range(1000):
        pick = np.concatenate([bysid[k] for k in rng.choices(ukeys, k=len(ukeys))])
        m = mask[pick]
        n = max(1, m.sum())
        ds.append((hc[pick] & m).sum() / n - (hb[pick] & m).sum() / n)
    return [float(np.percentile(ds, 2.5)), float(np.percentile(ds, 97.5))]


allm = np.ones(len(tdiff), bool)
sup = np.array([trn.get(x["f"]["cls"], 0) >= 20 for x in tdiff])
res["n_diff_test"] = len(tdiff)
res["all"] = dict(cls=float(hc.mean()), base=float(hb.mean()), diff_ci=pb(allm))
res["supported"] = dict(n=int(sup.sum()), cls=float(hc[sup].mean()), base=float(hb[sup].mean()), diff_ci=pb(sup))
print("diff-recoveries test", len(tdiff), res["all"], res["supported"])
pcl = {}
for c in sorted({x["f"]["cls"] for x in tdiff}):
    m = np.array([x["f"]["cls"] == c for x in tdiff])
    pcl[c] = dict(n=int(m.sum()), train_n=trn.get(c, 0), cls=float(hc[m].mean()), base=float(hb[m].mean()))
res["per_class"] = pcl
for c, v in pcl.items():
    print(c, v)
res["top3_templates"] = top3c
gaps = collections.defaultdict(list)
for x in rec:
    gaps[x["f"]["cls"]].append(x["f"]["rts"] - x["f"]["cts"])
res["gap_s"] = {c: dict(n=len(v), p25=float(np.percentile(v, 25)), med=float(np.median(v)), p75=float(np.percentile(v, 75)))
                for c, v in gaps.items() if len(v) >= 5}
print("gaps", json.dumps(res["gap_s"]))
if SHOW:
    random.seed(1)
    for c in ("live_guard", "unresolved", "sysgraph_guard", "heredoc_block", "approval_timeout", "tool_timeout"):
        xs = [x for x in te if x["f"]["cls"] == c and x["bucket"] == "diff"]
        for x in random.sample(xs, min(3, len(xs))):
            print(f"--- {c}\n BLOCKED {x['f']['tool']} {x['f']['args'][:160]!r}\n RECOVER {x['r']['tool']} {x['r']['args'][:160]!r}")
out.write_text(json.dumps(res, indent=1))
