"""R6 shared: session-state trigger. For each call, state = earlier SLOW failures (approval_timeout/tool_timeout) in the same
session whose result returned before this call was issued. Definitions (trigger fires on a call when state non-empty and ...):
 any   : always
 tool  : this call's tool == a prior failure's tool
 head  : tool + first word of command (terminal) / tool == a prior failure's
 sig   : tool + first 2 command tokens == a prior failure's"""
import json, pickle
from pathlib import Path
from collections import defaultdict
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
SLOW = ("approval_timeout", "tool_timeout")


def load():
    rows = pickle.load(open(W / "r5_calls.pkl", "rb"))
    sp = json.loads((W / "toolfail_split.json").read_text())
    rows = [r for r in rows if r["cts"] <= sp["until"]]
    return [r for r in rows if r["started"] < sp["cutoff"]], [r for r in rows if r["started"] >= sp["cutoff"]]


def cmd(r):
    try:
        return str(json.loads(r["args"]).get("command") or "")
    except Exception:
        return ""


def keys(r):
    t = cmd(r).split()
    return {"tool": r["tool"], "head": (r["tool"], t[0] if t else ""), "sig": (r["tool"], tuple(t[:2]))}


def triggers(rows):
    """returns dict def -> bool array aligned with rows (rows keep order)."""
    out = {d: [False] * len(rows) for d in ("any", "tool", "head", "sig")}
    by = defaultdict(list)
    for i, r in enumerate(rows):
        by[(r["profile"], r["sid"])].append(i)
    for k, ids in by.items():
        fails = [i for i in ids if rows[i]["cls"] in SLOW]
        if not fails:
            continue
        fk = {i: keys(rows[i]) for i in fails}
        for i in ids:
            prior = [j for j in fails if j != i and (rows[j]["rts"] or 9e18) <= (rows[i]["cts"] or 0)]
            if not prior:
                continue
            ki = keys(rows[i])
            out["any"][i] = True
            for d in ("tool", "head", "sig"):
                if any(fk[j][d] == ki[d] for j in prior):
                    out[d][i] = True
    return out
