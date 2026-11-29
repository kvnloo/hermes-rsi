"""r20: both-arm readability of a re-edit outcome (prereg results/r20_prereg.md)."""
import json, os, sqlite3, sys
from scipy.stats import beta

WORK = "/Volumes/sandbox/tek/rsi-lab/work/velocity/data.db"
STATE = os.path.expanduser("~/.hermes/profiles/poteto/state.db")
OUT = os.path.join(os.path.dirname(__file__), "..", "results")
EDIT = {"patch", "write_file"}


def cp(k, n):
    if n == 0:
        return (float("nan"),) * 2
    lo = 0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(0.975, k + 1, n - k)
    return round(lo, 3), round(hi, 3)


def paths(rows):
    """rows: (id, tool_calls json) -> list of (id, path)"""
    out = []
    for mid, tc in rows:
        try:
            for c in json.loads(tc or "[]"):
                f = c.get("function", {})
                if f.get("name") in EDIT:
                    a = json.loads(f.get("arguments") or "{}")
                    if a.get("path"):
                        out.append((mid, a["path"]))
        except Exception:
            pass
    return out


d = sqlite3.connect(f"file:{WORK}?mode=ro")
s = sqlite3.connect(f"file:{STATE}?mode=ro&immutable=1")
newest = s.execute("select max(timestamp) from messages").fetchone()[0]
units = d.execute("select session_id, ts, arm from decisions where n_changed>0 and evidence_present=0").fetchall()
res = []
for sid, ts, arm in units:
    lh = s.execute("select max(timestamp) from messages where session_id=? and role='user' and timestamp<=?", (sid, ts)).fetchone()[0] or 0
    turn = s.execute("select id, tool_calls from messages where session_id=? and role='assistant' and tool_calls is not null and timestamp>? and timestamp<=?", (sid, lh, ts)).fetchall()
    tp = {p for _, p in paths(turn)}
    after = s.execute("select id, tool_calls from messages where session_id=? and role='assistant' and tool_calls is not null and timestamp>? and timestamp<=?", (sid, ts, ts + 86400)).fetchall()
    ap = {p for _, p in paths(after)}
    uncens = ts + 86400 <= newest
    res.append(dict(sid=sid, arm=arm, n_turn_paths=len(tp), uncens=uncens, readable=bool(tp) and uncens, reedit=bool(tp & ap), n_after_edits=len(ap)))

lines = ["# r20 results (prereg results/r20_prereg.md)", "", f"units {len(res)}; newest state.db ts {newest:.0f}", ""]
summ = {}
for arm in ("control", "treat"):
    r = [x for x in res if x["arm"] == arm]
    n = len(r)
    rd = sum(x["readable"] for x in r)
    no_path = sum(x["n_turn_paths"] == 0 for x in r)
    cens = sum(not x["uncens"] for x in r)
    re = sum(x["reedit"] for x in r if x["readable"])
    summ[arm] = dict(n=n, readable=rd, no_path=no_path, censored=cens, reedit=re, read_frac=rd / n if n else None, read_ci=cp(rd, n), reedit_ci=cp(re, rd))
    lines.append(f"- {arm}: n {n}, readable {rd} ({rd/n:.3f}, CI {cp(rd,n)}), no edited path {no_path}, censored {cens}; re-edit among readable {re}/{rd} ({re/rd if rd else float('nan'):.3f}, CI {cp(re,rd)})")
lines.append("")
lines.append("Bar: readable >= 0.90 in each arm -> " + ("PASS" if all(v["read_frac"] is not None and v["read_frac"] >= 0.9 for v in summ.values()) else "FAIL"))
open(os.path.join(OUT, "r20_reedit.md"), "w").write("\n".join(lines) + "\n")
json.dump(dict(summary=summ, units=res), open(os.path.join(OUT, "r20_reedit.json"), "w"), indent=1)
print("\n".join(lines))
