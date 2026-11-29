import math, json
out = json.load(open("results/r38_cov_fresh.json"))
def w(c, n, z=1.96):
    p = c/n; den = 1+z*z/n; ctr = (p+z*z/(2*n))/den
    h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return ctr-h, ctr+h
a = [0, 0]; b = [0, 0]
for k, v in out["by_day"].items():
    t = a if k <= "2026-11-21" else b
    t[0] += v["sessions"]; t[1] += v["covered"]
la, ua = w(a[1], a[0]); lb, ub = w(b[1], b[0]); pa = a[1]/a[0]; pb = b[1]/b[0]; dd = pb-pa
r = dict(early=a, late=b, diff=dd,
         newcombe_ci=[dd-math.sqrt((pb-lb)**2+(ua-pa)**2), dd+math.sqrt((ub-pb)**2+(pa-la)**2)],
         note="post hoc, no prereg, no bar; fresh run of r38_split.py then r38_tail.py")
json.dump(r, open("results/r38_coverage_split.json", "w"), indent=1); print(r)
