"""Round-4: where do approval_timeout hours live, and do a few (tool, source, word) cells cover them out of sample?
Usage: python -I approval_r4.py <work_dir> <out_json>
Pre-registered (before looking at test): k=10 cells, min train matches 10, min train precision 0.30, greedy by marginal
train approval hours (gap call->result, floor 0). Bar: test hours covered >= 40% AND test precision >= 0.30.
Baseline: same selection rule on r2-style signature cells (tool|source|first 2 masked tokens).
Test = ALL calls in sessions started after the frozen cutoff (no first-in-session dedup); bootstrap by session."""
import collections, json, re, sqlite3, sys, random
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import toolfail as T

work, out = Path(sys.argv[1]), Path(sys.argv[2])
H = Path.home() / ".hermes/profiles"
sp = json.loads((work / "toolfail_split.json").read_text())
K, MINN, MINP = 10, 10, float(sys.argv[3]) if len(sys.argv) > 3 else 0.30  # argv[3] floor override = post hoc rerun


def cmdtext(a):
    try:
        d = json.loads(a)
        c = d.get("command") or d.get("code") or d.get("path") or " ".join(str(v) for v in d.values())
    except Exception:
        m = re.search(r'"(?:command|code|path)"\s*:\s*"((?:[^"\\]|\\.)*)', a)
        c = m.group(1).replace("\\n", "\n").replace('\\"', '"') if m else a
    return str(c)


def sig2(tool, source, cmd):
    cmd = re.sub(r"^(\s*#[^\n]*\n)+", "", cmd)
    cmd = re.sub(r"^\s*(cd\s+\S+\s*(;|&&)\s*)+", "", cmd)
    cmd = re.sub(r"'[^']*'|\"[^\"]*\"", "S", cmd)
    cmd = re.sub(r"/(?:[\w.~-]+/)*([\w.~-]+/[\w.~-]+|[\w.~-]+)", lambda m: "P/" + m.group(1), cmd)
    cmd = re.sub(r"\d+", "N", cmd)
    return f"{tool}|{source}|{' '.join(cmd.split()[:2])}"


WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{2,}")
rows = []
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{H / p / 'state.db'}?mode=ro", uri=True)
    src = {s: (so, st or 0) for s, so, st in c.execute("select id, source, started_at from sessions")}
    calls = {}
    for mid, sid, ts, tcs in c.execute("select id, session_id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                f = tc.get("function", {})
                calls[tc.get("id") or tc.get("call_id")] = (sid, ts, f.get("name", ""), f.get("arguments") or "")
        except Exception:
            continue
    seen = set()
    for tcid, ts, content in c.execute("select tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1"):
        if tcid not in calls:
            continue
        sid, cts, name, args = calls[tcid]
        if cts > sp["until"]:
            continue
        so, st = src.get(sid, ("?", 0))
        cmd = cmdtext(args[:4000])
        cls = T.classify(content)
        rows.append(dict(p=p, sid=p + sid, src=so, started=st, tool=name, gap=max(0.0, ts - cts), cls=cls,
                         pos=cls == "approval_timeout", s2=sig2(name, so, cmd), words=set(w.lower() for w in WORD.findall(cmd[:2500]))))
cut = sp["cutoff"]
tr = [r for r in rows if r["started"] < cut]
te = [r for r in rows if r["started"] >= cut]
print("rows", len(rows), "train", len(tr), "test", len(te), "pos train", sum(r["pos"] for r in tr), "pos test", sum(r["pos"] for r in te))
res = {"n": dict(train=len(tr), test=len(te), pos_train=sum(r["pos"] for r in tr), pos_test=sum(r["pos"] for r in te))}

# 1. where the hours live (all rows, approval_timeout only)
h = collections.defaultdict(lambda: [0, 0.0])
for r in rows:
    if r["pos"]:
        b = "0min" if r["gap"] < 60 else ("~5-10min" if r["gap"] < 1200 else "30min+")
        h[(r["src"], r["tool"], b)][0] += 1
        h[(r["src"], r["tool"], b)][1] += r["gap"] / 3600
tot = sum(v[1] for v in h.values())
res["hours_by_src_tool_gap"] = {"|".join(k): dict(n=v[0], h=round(v[1], 1)) for k, v in sorted(h.items(), key=lambda kv: -kv[1][1])[:14]}
res["total_approval_hours"] = tot
print("total approval hours (all rows)", round(tot, 1))
for k, v in list(res["hours_by_src_tool_gap"].items())[:10]:
    print("  ", k, v)
# granted approvals visible? successful calls with long gap
lg = collections.Counter()
for r in rows:
    if r["cls"] is None and r["tool"] in ("terminal", "execute_code") and r["gap"] >= 120:
        lg[r["src"]] += 1
res["ok_calls_gap_ge_120s_terminal_exec"] = dict(lg)
print("ok terminal/execute_code calls with gap>=120s by source (granted approvals not distinguishable from slow commands):", dict(lg))
# base rate of approval timeout by tool|source
br = collections.defaultdict(lambda: [0, 0])
for r in rows:
    br[(r["tool"], r["src"])][0] += 1
    br[(r["tool"], r["src"])][1] += r["pos"]
res["rate_tool_source"] = {"|".join(k): dict(n=v[0], pos=v[1], rate=round(v[1] / v[0], 4)) for k, v in br.items() if v[1] >= 10}


# 2. cell mining
def cells_of(r, kind):
    if kind == "sig2":
        return [r["s2"]]
    return [f"{r['tool']}|{r['src']}|w:{w}" for w in r["words"]]


def mine(kind):
    cnt = collections.Counter()
    pos = collections.Counter()
    for r in tr:
        for c in cells_of(r, kind):
            cnt[c] += 1
            pos[c] += r["pos"]
    cand = {c for c in cnt if cnt[c] >= MINN and pos[c] / cnt[c] >= MINP}
    members = collections.defaultdict(list)
    for i, r in enumerate(tr):
        if r["pos"]:
            for c in cells_of(r, kind):
                if c in cand:
                    members[c].append(i)
    covered, chosen = set(), []
    for _ in range(K):
        best, bg = None, 0
        for c, ms in members.items():
            g = sum(tr[i]["gap"] for i in ms if i not in covered)
            if g > bg:
                best, bg = c, g
        if best is None:
            break
        chosen.append(best)
        covered |= set(members[best])
    return chosen, cnt, pos


tot_te = sum(r["gap"] for r in te if r["pos"])
sess = sorted({r["sid"] for r in te})
idx = {s: [] for s in sess}
for i, r in enumerate(te):
    idx[r["sid"]].append(i)
rng = random.Random(0)
for kind in ("sig2", "word"):
    chosen, cnt, pos = mine(kind)
    ch = set(chosen)
    m = np.array([any(c in ch for c in cells_of(r, kind)) for r in te])
    ispos = np.array([r["pos"] for r in te])
    gap = np.array([r["gap"] for r in te])
    cov_h = (gap * (m & ispos)).sum() / max(1e-9, (gap * ispos).sum())
    prec = (m & ispos).sum() / max(1, m.sum())

    def boot(fn):
        v = []
        for _ in range(500):
            pick = np.concatenate([np.array(idx[s]) for s in rng.choices(sess, k=len(sess))])
            v.append(fn(m[pick], ispos[pick], gap[pick]))
        return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
    ci_cov = boot(lambda mm, pp, gg: (gg * (mm & pp)).sum() / max(1e-9, (gg * pp).sum()))
    ci_prec = boot(lambda mm, pp, gg: (mm & pp).sum() / max(1, mm.sum()))
    per = []
    for c in chosen:
        trn, trp = cnt[c], pos[c]
        tm = [r for r in te if c in cells_of(r, kind)]
        per.append(dict(cell=c, train_n=trn, train_prec=round(trp / trn, 3), test_n=len(tm), test_pos=sum(r["pos"] for r in tm),
                        test_prec=round(sum(r["pos"] for r in tm) / len(tm), 3) if tm else None,
                        test_h=round(sum(r["gap"] for r in tm if r["pos"]) / 3600, 1)))
    # per-source test hours covered
    bysrc = collections.defaultdict(lambda: [0.0, 0.0])
    for r, mm in zip(te, m):
        if r["pos"]:
            bysrc[r["src"]][1] += r["gap"] / 3600
            if mm:
                bysrc[r["src"]][0] += r["gap"] / 3600
    res[kind] = dict(cells=per, test_hours_total=tot_te / 3600, cov_hours=float(cov_h), cov_ci=ci_cov, test_prec=float(prec), prec_ci=ci_prec,
                     matches=int(m.sum()), pos_matched=int((m & ispos).sum()), pos_total=int(ispos.sum()), match_rate=float(m.mean()),
                     cov_events=float((m & ispos).sum() / max(1, ispos.sum())), by_src={k: [round(a, 1), round(b, 1)] for k, (a, b) in bysrc.items()})
    print("==", kind, "cov_hours", round(cov_h, 3), ci_cov, "prec", round(prec, 3), ci_prec, "matches", int(m.sum()), "events cov", round(res[kind]["cov_events"], 3), "test hours", round(tot_te / 3600, 1))
    print("   by src [covered_h, total_h]", res[kind]["by_src"])
    for d in per:
        print("   ", d)
out.write_text(json.dumps(res, indent=1, default=str))
