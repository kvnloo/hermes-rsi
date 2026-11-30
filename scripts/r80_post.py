# post hoc (after r80 numbers seen): JSON-key marker, classifier-based timeout, timeout-only ratio
import sys, json, sqlite3, collections, datetime
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
from rsi_sidecar.toolfail import classify
import numpy as np
from pathlib import Path
D = lambda s: datetime.datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc).timestamp()
E0, R0 = D("2026-11-23"), D("2026-11-29")
PAT = "timed out without user response"
out = {}
for prof in ["tek", "poteto", "pc"]:
    c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro" % prof, uri=True)
    S = {"E": collections.defaultdict(lambda: np.zeros(5, int)), "R": collections.defaultdict(lambda: np.zeros(5, int))}
    fp = {"E": 0, "R": 0}
    for sid, t, content in c.execute("select session_id, timestamp, content from messages where role='tool' and tool_name='terminal' and active=1 and timestamp>=?", (E0,)):
        content = content or ""
        w = "R" if t >= R0 else "E"
        try:
            j = json.loads(content)
            key = isinstance(j, dict) and "approval" in j
        except Exception:
            key = False
        sub = '"approval":' in content
        raw = PAT in content
        cl = classify(content) == "approval_timeout"
        fp[w] += int(raw and not cl)
        S[w][sid] += np.array([1, key, sub, raw, cl])
    arr = {w: np.array(list(S[w].values()) or [np.zeros(5, int)]) for w in S}
    e, r = arr["E"].sum(0), arr["R"].sum(0)

    def ratio(e, r, i):
        return (r[i] / r[0]) / (e[i] / e[0]) if e[i] and r[0] and e[0] else float("nan")

    rng = np.random.default_rng(1)
    bs = {1: [], 4: []}
    for _ in range(2000):
        ee = arr["E"][rng.integers(0, len(arr["E"]), len(arr["E"]))].sum(0)
        rr = arr["R"][rng.integers(0, len(arr["R"]), len(arr["R"]))].sum(0)
        for i in bs:
            x = ratio(ee, rr, i)
            if x == x:
                bs[i].append(x)
    ci = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if v else None
    out[prof] = dict(cols="terminal,key_marker,substr_marker,raw_timeout,classified_timeout", earlier=e.tolist(), recent=r.tolist(),
                     raw_not_classified=fp, key_marker_ratio=ratio(e, r, 1), key_ci=ci(bs[1]),
                     classified_timeout_ratio=ratio(e, r, 4), tt_ci=ci(bs[4]))
Path("/Volumes/sandbox/tek/rsi-lab/wt/failures/results/r80_post.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out))
