"""R5 step 1 (orientation, TRAIN rows only for family design): where are tool_timeout hours by family/mechanism?
Also prints test positive count/hours for power. Usage: python -I tt_family_r5.py"""
import collections, json, pickle, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
rows = pickle.load(open(W / "r5_calls.pkl", "rb"))
sp = json.loads((W / "toolfail_split.json").read_text())


def cmd_of(r):
    try:
        d = json.loads(r["args"])
        return str(d.get("command") or d.get("code") or ""), d.get("timeout"), bool(d.get("background"))
    except Exception:
        return r["args"], None, False


def mech(r):
    h = r["head"]
    if "exit124" in h or '"exit_code": 124' in h or '"exit_code":124' in h:
        return "exit124"
    return "tool_level"


tt = [r for r in rows if r["cls"] == "tool_timeout" and r["cts"] <= sp["until"]]
for part, f in (("train", lambda r: r["started"] < sp["cutoff"]), ("test", lambda r: r["started"] >= sp["cutoff"])):
    P = [r for r in tt if f(r)]
    print(part, "n", len(P), "hours", round(sum(r["gap"] for r in P) / 3600, 1))
    if part == "train":
        m = collections.Counter(); mh = collections.Counter()
        for r in P:
            k = (mech(r), r["tool"]); m[k] += 1; mh[k] += r["gap"] / 3600
        for k, n in m.most_common(8): print("  mech", k, n, round(mh[k], 1), "h")
        fam = collections.Counter(); fh = collections.Counter()
        for r in P:
            c, to, bg = cmd_of(r)
            if re.search(r"\b(sleep\s+\d{2,}|poll|wait)\b", c): k = "sleep/poll/wait"
            elif re.search(r"\b(find|grep -r\w*|rg|du|mdfind|ls -R)\b", c) and not re.search(r"\bssh\b", c): k = "scan"
            elif re.search(r"\b(ssh|scp|rsync)\b", c): k = "ssh/remote"
            elif re.search(r"\b(pytest|npm|pnpm|yarn|make|cargo|docker|smoke|build)\b|\.py\b|\.sh\b", c): k = "job/script"
            elif r["tool"] != "terminal": k = "non-terminal:" + r["tool"]
            else: k = "other"
            fam[k] += 1; fh[k] += r["gap"] / 3600
        for k, n in fam.most_common(): print("  fam", k, n, round(fh[k], 1), "h")
        g = sorted(r["gap"] for r in P)
        print("  gap pct", [round(g[int(len(g) * q)]) for q in (.1, .25, .5, .75, .9, .99)])
        tos = collections.Counter(cmd_of(r)[1] for r in P)
        print("  declared timeout (full args)", tos.most_common(8), "none share", round(sum(1 for r in P if cmd_of(r)[1] is None) / len(P), 2))
