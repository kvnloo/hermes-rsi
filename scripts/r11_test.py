"""r11 primary (see notes/r11_prereg.md). Usage: python -I r11_test.py rows.json out.json
Unit = session. First blocked pycmd call (o in deny/timeout) at assistant-message level (calls sharing mid collapse).
Metric = share of sessions with a LATER-message pycmd call that is also blocked (deny or timeout).
Primary window: ts >= 11-28 (test). Secondary: train (<11-28), and train+test stratified by source.
"""
import json, sys, datetime, random, collections
CUT = datetime.datetime(2026, 11, 28, tzinfo=datetime.UTC).timestamp()
R = json.load(open(sys.argv[1]))
by = collections.defaultdict(list)
for r in R:
    by[(r["p"], r["sid"])].append(r)


def sessions(lo, hi, src=None):
    out = []
    for (p, sid), rs in by.items():
        rs = sorted(rs, key=lambda r: (r["mid"], r["ts"]))
        if src and rs[0]["src"] != src:
            continue
        blk = [r for r in rs if r["py"] and r["o"] in ("deny", "timeout") and lo <= r["ts"] < hi]
        if not blk:
            continue
        f = blk[0]
        later = [r for r in rs if r["mid"] > f["mid"]]
        rep = [r for r in later if r["py"] and r["o"] in ("deny", "timeout")]
        rep_any = [r for r in later if r["o"] in ("deny", "timeout")]
        out.append(dict(key=(p, sid), src=f["src"], arm=f["o"], later=len(later) > 0, rep=len(rep) > 0, rep_any=len(rep_any) > 0, nrep=len(rep)))
    return out


def rate(S, k):
    return sum(s[k] for s in S) / max(1, len(S))


def boot(A, B, k, n=4000, seed=0):
    rnd = random.Random(seed)
    d = []
    for _ in range(n):
        a = [rnd.choice(A) for _ in A]
        b = [rnd.choice(B) for _ in B]
        d.append(rate(a, k) - rate(b, k))
    d.sort()
    return d[int(.025 * n)], d[int(.975 * n)]


res = {}
for name, lo, hi in (("test", CUT, 9e12), ("train", 0, CUT), ("all", 0, 9e12)):
    S = sessions(lo, hi)
    D = [s for s in S if s["arm"] == "deny"]
    T = [s for s in S if s["arm"] == "timeout"]
    x = dict(n_deny=len(D), n_timeout=len(T))
    for k in ("rep", "rep_any", "later"):
        x[k] = dict(deny=rate(D, k), timeout=rate(T, k))
    if D and T:
        x["rep_diff_deny_minus_timeout"] = rate(D, "rep") - rate(T, "rep")
        x["rep_diff_ci"] = boot(D, T, "rep")
    both = [s for s in D if s["later"]], [s for s in T if s["later"]]
    if both[0] and both[1]:
        x["rep_given_later"] = dict(deny=rate(both[0], "rep"), timeout=rate(both[1], "rep"), n=(len(both[0]), len(both[1])))
        x["rep_given_later_ci"] = boot(both[0], both[1], "rep")
    x["by_src_arm"] = {"%s/%s" % (s, a): [sum(1 for q in S if q["src"] == s and q["arm"] == a), round(rate([q for q in S if q["src"] == s and q["arm"] == a], "rep"), 3)] for s in ("kanban", "subagent") for a in ("deny", "timeout")}
    res[name] = x
json.dump(res, open(sys.argv[2], "w"), indent=1)
print(json.dumps(res, indent=1))
