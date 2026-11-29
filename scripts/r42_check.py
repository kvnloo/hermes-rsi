"""r42 runnability check: do pre-November turns carry tool-failure text? Read-only, no metric."""
import json, re, collections, sys

path = sys.argv[1]
pats = {
    "exit124": r"exit(?: code)?[: ]+124|timed out after",
    "approval": r"approval (?:timed out|request)|not approved",
    "shape": r"python -c|<<\s*.?EOF|execute_code",
    "guard": r"sysgraph|preflight|blocked by",
}
cnt = collections.defaultdict(collections.Counter)
sess = collections.defaultdict(set)
keys = None
for line in open(path):
    d = json.loads(line)
    keys = keys or list(d)
    m, a = d["started"][:7], d["agent"]
    t = d.get("reply", "") or ""
    cnt[(m, a)]["n"] += 1
    for k, p in pats.items():
        if re.search(p, t, re.I):
            cnt[(m, a)][k] += 1
            sess[(m, a, k)].add(d["sid"])
print(keys)
for k in sorted(cnt):
    print(k, dict(cnt[k]), {p: len(sess[(k[0], k[1], p)]) for p in pats})
