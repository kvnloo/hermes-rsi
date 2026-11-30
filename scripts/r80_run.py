import json, sqlite3, collections, datetime
import numpy as np
from pathlib import Path
D = lambda s: datetime.datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc).timestamp()
E0, E1, R0 = D("2026-11-23"), D("2026-11-29"), D("2026-11-29")
PAT = "timed out without user response"
out = {}
for prof in ["tek", "poteto", "pc"]:
    c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro" % prof, uri=True)
    sess = {"E": collections.defaultdict(lambda: [0, 0, 0]), "R": collections.defaultdict(lambda: [0, 0, 0])}
    day = collections.defaultdict(lambda: [0, 0, 0])
    last = 0
    for sid, t, content in c.execute("select session_id, timestamp, content from messages where role='tool' and tool_name='terminal' and active=1 and timestamp>=?", (E0,)):
        content = content or ""
        mk = '"approval":' in content
        to = PAT in content
        w = "R" if t >= R0 else "E"
        last = max(last, t)
        for acc in (sess[w][sid], day[datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%m-%d")]):
            acc[0] += 1; acc[1] += (mk or to); acc[2] += to
    def tot(w, idx=None):
        a = np.array(list(sess[w].values()) or [[0, 0, 0]])
        return a.sum(0)
    e, r = tot("E"), tot("R")
    rate = lambda a: a[1] / a[0] if a[0] else float("nan")
    ratio = rate(r) / rate(e) if rate(e) else float("nan")
    keys = {w: list(sess[w]) for w in sess}
    rng = np.random.default_rng(0)
    bs = []
    for _ in range(2000):
        ee = np.array([sess["E"][keys["E"][k]] for k in rng.integers(0, len(keys["E"]), len(keys["E"]))]).sum(0) if keys["E"] else np.zeros(3)
        rr = np.array([sess["R"][keys["R"][k]] for k in rng.integers(0, len(keys["R"]), len(keys["R"]))]).sum(0) if keys["R"] else np.zeros(3)
        if ee[0] and rr[0] and ee[1]:
            bs.append((rr[1] / rr[0]) / (ee[1] / ee[0]))
    ci = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))] if bs else None
    out[prof] = dict(earlier=dict(terminal=int(e[0]), gate=int(e[1]), timeout=int(e[2]), rate=rate(e)),
                     recent=dict(terminal=int(r[0]), gate=int(r[1]), timeout=int(r[2]), rate=rate(r)),
                     ratio=ratio, ratio_ci=ci,
                     timeout_share_earlier=(e[2] / e[1] if e[1] else None), timeout_share_recent=(r[2] / r[1] if r[1] else None),
                     last_ts=datetime.datetime.fromtimestamp(last, datetime.timezone.utc).isoformat(),
                     by_day={k: dict(terminal=v[0], gate=v[1], timeout=v[2]) for k, v in sorted(day.items())})
t = out["tek"]
if t["recent"]["terminal"] < 1500 or not t["ratio_ci"]:
    v = "INCONCLUSIVE"
elif t["ratio"] <= 0.25 and t["ratio_ci"][1] < 0.5:
    v = "KEEP-collapsed"
elif t["ratio"] >= 0.75:
    v = "DROP-alive"
else:
    v = "INCONCLUSIVE"
out["verdict"] = v
Path("/Volumes/sandbox/tek/rsi-lab/wt/failures/results/r80_out.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
