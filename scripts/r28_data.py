"""r28 data builder: detector-flagged terminal/execute_code calls, whole window, with kevin_header block label.
Writes work/failures/r28_rows.jsonl.gz. Gate mode prints COUNTS ONLY (blocks, sessions with a block, flagged calls).
"""
import collections, gzip, json, sqlite3, sys, multiprocessing as mp
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/failures/sidecar")
sys.path.insert(1, "/Users/kvn/.hermes/hermes-agent")
from rsi_sidecar import toolfail as T
from tools.approval_detection import detect_dangerous_command as det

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
rows = [r for r in rows if r["tool"] in ("terminal", "execute_code")]


def cmd(r):
    try:
        a = json.loads(r["full"])
        return (a.get("command") or a.get("code")) if isinstance(a, dict) else None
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
out = []
for r, c in zip(rows, cmds):
    d = ds.get(c) if c else None
    hdr = bool(c and "KEVIN" in c.upper() and "WHY" in c.upper())
    out.append({"profile": r["profile"], "sid": r["sid"], "ts": r["ts"], "source": r["source"], "tool": r["tool"],
                "flag": bool(d), "hdr": hdr, "cls": r["cls"], "kh": r["cls"] == "kevin_header"})
out.sort(key=lambda r: (r["profile"], r["sid"], r["ts"]))
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
with gzip.open(W / "r28_rows.jsonl.gz", "wt") as f:
    for r in out:
        f.write(json.dumps(r) + "\n")
kh = [r for r in out if r["kh"]]
print("terminal/execute_code calls", len(out), "detector-flagged", sum(r["flag"] for r in out))
print("kevin_header blocks", len(kh), "sessions with >=1 block", len({(r["profile"], r["sid"]) for r in kh}))
print("first block ts", min(r["ts"] for r in kh) if kh else None)
print("blocks by source", dict(collections.Counter(r["source"] for r in kh)))
