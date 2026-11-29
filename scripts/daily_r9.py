"""Round 9: daily approval_timeout / tool_timeout counts+hours by source, plus timeout-text variants, all 3 profiles.
Usage: python -I daily_r9.py <out.json>"""
import collections, json, re, sqlite3, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import toolfail as T
H = Path.home() / ".hermes/profiles"
rows = []
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:{H / p / 'state.db'}?mode=ro", uri=True)
    src = {s: so for s, so in c.execute("select id, source from sessions")}
    calls = {}
    for sid, ts, tcs in c.execute("select session_id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                calls[tc.get("id") or tc.get("call_id")] = (sid, ts)
        except Exception:
            pass
    for tcid, ts, content in c.execute("select tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1"):
        if tcid not in calls:
            continue
        cl = T.classify(content)
        if cl != "approval_timeout":
            continue
        sid, cts = calls[tcid]
        m = re.search(r"timed out without user response[^\"]{0,120}", content)
        rows.append((p, src.get(sid, "?"), cts, ts - cts, m.group(0) if m else content[:120]))
out = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0.0]))
txt = collections.defaultdict(collections.Counter)
for p, s, cts, g, t in rows:
    d = datetime.datetime.utcfromtimestamp(cts).strftime("%m-%d")
    out[d][s][0] += 1
    out[d][s][1] += g / 3600
    txt[d][re.sub(r"\d+", "N", t)[:70]] += 1
res = {d: {k: [v[0], round(v[1], 1)] for k, v in sorted(m.items())} for d, m in sorted(out.items())}
Path(sys.argv[1]).write_text(json.dumps({"daily": res, "text": {d: dict(c) for d, c in txt.items()}}, indent=1))
for d in sorted(res)[-10:]:
    print(d, res[d])
for d in sorted(txt)[-4:]:
    print(d, txt[d].most_common(3))
