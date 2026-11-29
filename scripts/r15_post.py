"""r15 post hoc: which cron jobs/commands behind rule+source fires; cron fire volume train vs test."""
import collections, json, re, sqlite3, sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))
sys.path.insert(1, "/Users/kvn/.hermes/hermes-agent")
from rsi_sidecar import toolfail as T
from tools.approval_detection import detect_dangerous_command as det

PRIM = {"script_flag_block", "recursive_delete_block", "heredoc_block"}
FAM = ("script execution via", "heredoc", "recursive delete")
work = Path(sys.argv[1])
sp = json.loads((work / "toolfail_split.json").read_text())
H = Path.home() / ".hermes/profiles"
out = []
tot = collections.Counter()
for p in ("tek", "poteto", "pc"):
    db = str(H / p / "state.db")
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    fa = {}
    for tcs, in c.execute("select tool_calls from messages where role='assistant' and tool_calls is not null and active=1"):
        try:
            for tc in json.loads(tcs):
                f = tc.get("function", {})
                fa[tc.get("id") or tc.get("call_id")] = f.get("arguments") or ""
        except Exception:
            pass
    for r in T.extract(db, p):
        if r["source"] != "cron" or r["ts"] > sp["until"]:
            continue
        side = "test" if r["started"] >= sp["cutoff"] else "train"
        try:
            cm = json.loads(fa.get(r["tcid"], "")).get("command")
        except Exception:
            cm = None
        if not cm or "cron" and not any(k in cm for k in ("-c", "-e", "<<", "rm")):
            continue
        res = det(cm)
        if res[0] and res[1] and any(f in res[1] for f in FAM):
            tot[side] += 1
            if side == "test":
                norm = re.sub(r"\d+", "#", re.sub(r"\s+", " ", cm))[:110]
                out.append((r["sid"], norm, r["cls"]))
print("cron rule fires (all rows, not dedup) train/test", dict(tot))
print("test cron fires", len(out), "distinct sessions", len({o[0] for o in out}), "distinct norm cmds", len({o[1] for o in out}))
for k, v in collections.Counter((o[1], o[2]) for o in out).most_common(15):
    print(v, k)
