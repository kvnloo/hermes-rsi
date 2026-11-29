"""Round-4: where do approval_timeout hours live, and do a few (tool, source, word) cells cover them out of sample?
Round-8 answered-share proxy. Usage: python -I answered_r8.py <work_dir> <out_json>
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

# PRE-REGISTERED (written before test counted). Cells = sig2 (tool|source|first 2 masked tokens) with >=3 train approval timeouts
# in the SAME source. Test: first call per (session,sig2) only. Band = non-blocked result (cls None), gap 5s..1500s.
# A = band/(band+timeouts) is an UPPER bound of answered share. Bg = band rate among ok calls of same tool+source in cells with 0 train timeouts.
# Groups: UNATT = kanban+subagent (+cron reported separately), CONTROL = gui. KEEP(fail-fast) if UNATT upper CI <=0.10 and control point >=0.20;
# DROP if UNATT lower CI >0.10; else INCONCLUSIVE (control <0.20 => proxy blind => INCONCLUSIVE). Bootstrap by session, 2000.
cut = sp["cutoff"]
tr = [r for r in rows if r["started"] < cut]
te = [r for r in rows if r["started"] >= cut]
LO, HI = 5.0, 1500.0
cnt = collections.Counter(r["s2"] for r in tr if r["pos"])
cells = {c for c, n in cnt.items() if n >= 3}
print("rows", len(rows), "train", len(tr), "test", len(te), "cells", len(cells))
GR = {"UNATT": ("kanban", "subagent"), "CONTROL": ("gui",), "CRON": ("cron",)}
# bg band rate from train+test non-cell ok calls (tool,source)
def band(r): return r["cls"] is None and LO <= r["gap"] < HI
bgn = collections.Counter(); bgb = collections.Counter()
for r in tr:
    if r["s2"] not in cells and r["cls"] is None:
        bgn[(r["tool"], r["src"])] += 1; bgb[(r["tool"], r["src"])] += band(r)
seen = set(); first = []
for r in te:
    if r["s2"] in cells and (r["sid"], r["s2"]) not in seen:
        seen.add((r["sid"], r["s2"])); first.append(r)
res = {"n": dict(train=len(tr), test=len(te), cells=len(cells), test_first_in_cells=len(first)), "groups": {}}
rng = random.Random(0)
for g, srcs in GR.items():
    rr = [r for r in first if r["src"] in srcs]
    def stat(rs):
        b = sum(band(r) for r in rs); t = sum(r["pos"] for r in rs)
        bg = sum(bgb[(r["tool"], r["src"])] / max(1, bgn[(r["tool"], r["src"])]) for r in rs if r["cls"] is None)
        return b, t, bg
    b, t, bg = stat(rr)
    sess = sorted({r["sid"] for r in rr}); by = collections.defaultdict(list)
    for r in rr: by[r["sid"]].append(r)
    vals = []
    for _ in range(2000):
        rs = [x for s in (rng.choice(sess) for _ in sess) for x in by[s]] if sess else []
        bb, tt, _g = stat(rs)
        vals.append(bb / (bb + tt) if bb + tt else float("nan"))
    v = np.array([x for x in vals if x == x])
    A = b / (b + t) if b + t else float("nan")
    ci = [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if len(v) else None
    res["groups"][g] = dict(n=len(rr), sessions=len(sess), band=b, timeouts=t, A_upper=A, ci=ci, bg_expected_band=round(bg, 2),
                            A_bgcorr=(max(0, b - bg) / (max(0, b - bg) + t) if b + t else None))
    print(g, res["groups"][g])
Path(out).write_text(json.dumps(res, indent=1))
