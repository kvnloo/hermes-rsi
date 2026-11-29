"""R5 shared loader: one row per tool call, FULL arguments (no 500-char cut), gap, class, result head.
Cached to work/failures/r5_calls.pkl so baseline and variant use ONE extract."""
import json, sqlite3, pickle, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
from rsi_sidecar import toolfail as T
H = Path.home() / ".hermes/profiles"
OUT = Path("/Volumes/sandbox/tek/rsi-lab/work/failures/r5_calls.pkl")


def build():
    rows = []
    for p in ("tek", "poteto", "pc"):
        c = sqlite3.connect(f"file:{H / p / 'state.db'}?mode=ro", uri=True)
        src = {s: (so, st or 0) for s, so, st in c.execute("select id, source, started_at from sessions")}
        calls = {}
        for mid, sid, ts, tcs in c.execute("select id, session_id, timestamp, tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
            try:
                for tc in json.loads(tcs):
                    f = tc.get("function", {})
                    calls[tc.get("id") or tc.get("call_id")] = (mid, sid, ts, f.get("name", ""), f.get("arguments") or "")
            except Exception:
                pass
        for rid, tcid, ts, content in c.execute("select id, tool_call_id, timestamp, content from messages where role='tool' and tool_call_id is not null and active=1"):
            if tcid not in calls:
                continue
            mid, sid, cts, name, args = calls[tcid]
            so, st = src.get(sid, ("?", 0))
            rows.append(dict(profile=p, sid=sid, cmid=mid, rid=rid, cts=cts, rts=ts, gap=(ts or 0) - (cts or 0), tool=name,
                             source=so, started=st, args=args, cls=T.classify(content), head=(content or "")[:300]))
    return rows


if __name__ == "__main__":
    r = build()
    pickle.dump(r, open(OUT, "wb"))
    print(len(r), "calls ->", OUT)
