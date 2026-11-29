import csv, re, sys, json, math
tsv, out = sys.argv[1], sys.argv[2]
rows = list(csv.DictReader(open(tsv), delimiter="\t"))
norm = lambda s: re.sub(r"\s+", " ", s.strip().lower())
INJ = re.compile(r"^\s*\[(your active task list|context|system|note|important)", re.I)
seen = set()
for r in rows:
    t = r["text"]
    if INJ.match(t):
        r["c"] = "injection"
    else:
        k = norm(t)
        if k in seen:
            r["c"] = "duplicate"
        else:
            seen.add(k); r["c"] = "clean"
M = {"M1": (["8074a2", "58753f"], ["76791", "76797", "129288"]),
     "M2": (["a2c75f", "98480b", "de8e64"], ["21409", "70118", "73664", "73689", "73698"])}
res = {}
for m, (ss, ids) in M.items():
    d = {"sessions": {}, "ids": {}}
    for s in ss:
        rr = [r for r in rows if r["session_id"].endswith(s)]
        d["sessions"][s] = {"unique_sessions": len({r["session_id"] for r in rr}), "rows": len(rr),
                            "cats": {c: sum(r["c"] == c for r in rr) for c in ("clean", "duplicate", "injection")}}
    for i in ids:
        r = next((r for r in rows if r["msg_id"] == i), None)
        d["ids"][i] = None if r is None else {"class": r["c"], "session": r["session_id"], "text": r["text"][:160]}
    res[m] = d
k = sum(bool(v) and v["class"] == "clean" for d in res.values() for v in d["ids"].values())
n = 8; p = k / n; z = 1.96
c = (p + z*z/(2*n)) / (1 + z*z/n); h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
res["k"] = int(k); res["wilson"] = [c-h, c+h]
json.dump(res, open(out, "w"), indent=1); print(json.dumps(res, indent=1))
