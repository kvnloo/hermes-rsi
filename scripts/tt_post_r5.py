"""R5 post hoc checks (NOT pre-registered) on the rule fired in tt_test_r5.py. Usage: python -I tt_post_r5.py"""
import json, pickle, re, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
W = Path("/Volumes/sandbox/tek/rsi-lab/work/failures")
rows = pickle.load(open(W / "r5_calls.pkl", "rb"))
sp = json.loads((W / "toolfail_split.json").read_text())
rows = [r for r in rows if r["cts"] <= sp["until"]]
NOSSH = r"(?s)^(?!.*\b(ssh|scp|rsync)\b)"
FR = re.compile(NOSSH + r".*\bfind\s+(/|~|\$HOME|/Users/\w+|/Users/\w+/(workspace|\.hermes))(\s|/\s|$)")
MD = re.compile(r"\bmdfind\b")


def cmd(r, n=None):
    try:
        c = str(json.loads(r["args"]).get("command") or "")
    except Exception:
        c = r["args"]
    return c


def mt(r, rx, trunc):
    if r["tool"] != "terminal":
        return False
    a = r["args"][:500] if trunc else r["args"]
    return bool(rx.search(cmd(dict(r, args=a))))


for part, f in (("train", lambda r: r["started"] < sp["cutoff"]), ("test", lambda r: r["started"] >= sp["cutoff"])):
    P = [r for r in rows if f(r)]
    for name, fn in (("find_root", lambda r: mt(r, FR, False)), ("mdfind", lambda r: mt(r, MD, False)),
                     ("combined", lambda r: mt(r, FR, False) or mt(r, MD, False)),
                     ("combined_trunc500", lambda r: mt(r, FR, True) or mt(r, MD, True))):
        F = [r for r in P if fn(r)]
        H = [r for r in F if r["cls"] == "tool_timeout"]
        print(part, name, "fires", len(F), "hits", len(H), "prec", round(len(H) / max(1, len(F)), 3), "hours", round(sum(r["gap"] for r in H) / 3600, 2))
    if part == "test":
        F = [r for r in P if mt(r, FR, False) or mt(r, MD, False)]
        H = [r for r in F if r["cls"] == "tool_timeout"]
        sf = Counter((r["profile"], r["sid"]) for r in F); sh = Counter((r["profile"], r["sid"]) for r in H)
        print("distinct sessions fires", len(sf), "max share", round(max(sf.values()) / len(F), 2), "| hits sessions", len(sh),
              "top3 hit sessions", sh.most_common(3), "max hit share", round(max(sh.values()) / len(H), 2))
        seen, first = set(), 0
        for r in sorted(F, key=lambda r: r["rid"]):
            k = (r["profile"], r["sid"])
            if k in seen: continue
            seen.add(k); first += r["cls"] == "tool_timeout"
        print("first-in-session fires", len(seen), "first-in-session hits", first)
        late = sum(1 for r in H if not (FR.search(cmd(r)[:500]) or MD.search(cmd(r)[:500])) )
        print("hits whose match starts past char 500:", late)
        print("hit mechanism", Counter(("exit124" if "124" in r["head"] else "tool_level") for r in H))
        def dto(r):
            try: return json.loads(r["args"]).get("timeout")
            except Exception: return "?"
        print("declared timeouts", Counter(dto(r) for r in H).most_common(8))
        print("sources of hits", Counter(r["source"] for r in H))
        ts = sorted(r["cts"] for r in F); print("fire window hours", round((ts[-1] - ts[0]) / 3600, 1))
# train: does -maxdepth / -prune / narrower root separate find_root successes from timeouts?
P = [r for r in rows if r["started"] < sp["cutoff"] and mt(r, FR, False)]
for nm, rx in (("maxdepth", r"-maxdepth"), ("prune", r"-prune"), ("-path/-name", r"-(i?name|path)"), ("head", r"\|\s*head"), ("timeout-N prefix", r"\btimeout \d+"), ("xdev", r"-xdev")):
    a = [r for r in P if re.search(rx, cmd(r))]; b = [r for r in P if not re.search(rx, cmd(r))]
    pa = sum(r["cls"] == "tool_timeout" for r in a) / max(1, len(a)); pb = sum(r["cls"] == "tool_timeout" for r in b) / max(1, len(b))
    print(f"train find_root with {nm}: n={len(a)} prec={pa:.2f} | without: n={len(b)} prec={pb:.2f}")
