exec(open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r81_run.py").read())
print("--- post hoc per token, confirm half: fail share vs ctrl share")
for t in fam:
    f = sum(t in p["add"] for p in Pc) / len(Pc)
    c = sum(t in p["add"] for p in Cc) / len(Cc)
    print(t, round(f, 3), round(c, 3))
Fp = {"@key:timeout", "@key:background", "@key:notify"}
f = sum(bool(p["add"] & Fp) for p in Pc) / len(Pc)
c = sum(bool(p["add"] & Fp) for p in Cc) / len(Cc)
print("param-only (timeout/background/notify)", round(f, 3), round(c, 3))
print("fail heads", collections.Counter(p["head"] for p in Pc).most_common(8))
