import json, itertools, statistics as st
R = "/Volumes/sandbox/tek/rsi-lab/wt/velocity/results/"
d = json.load(open("/Volumes/sandbox/tek/rsi-lab/tracks/velocity/results/r8_jepa_refresh.json"))
TOL = 0.005
a = [r[0] for r in d["mse_base"]]
nce = [r[0] for r in d["nce_base"]]
pairs = [(c, n) for c, n in itertools.product(range(5), repeat=2) if c != n]
rej = sum(a[n] < a[c] - TOL for c, n in pairs)
out = {"t1_seeds": a, "sd": st.stdev(a), "max_pair_diff": max(a) - min(a),
       "aa_reject": rej, "aa_pairs": len(pairs), "aa_rate": rej / len(pairs)}
out["planted"] = {str(dl): sum(a[n] - dl < a[c] - TOL for c, n in pairs) / len(pairs) for dl in (0.005, 0.01, 0.02, 0.04)}
out["nce_vs_mse_reject"] = sum(nce[n] < a[c] - TOL for c in range(5) for n in range(5)) / 25
# tolerance giving <=5% false reject
for tol in (0.005, 0.0055, 0.006, 0.0065, 0.007):
    out[f"aa_rate_tol_{tol}"] = sum(a[n] < a[c] - tol for c, n in pairs) / len(pairs)
# same with variant seeds (different data, 5 more points) pooled to 10 values
v = [r[0] for r in d["mse_var"]]
pool = a + v
pp = [(c, n) for c, n in itertools.product(range(10), repeat=2) if c != n]
out["pooled10_aa_rate"] = sum(pool[n] < pool[c] - TOL for c, n in pp) / len(pp)
out["pooled10_sd"] = st.stdev(pool)
json.dump(out, open(R + "r22_retain_aa.json", "w"), indent=1)
print(json.dumps(out, indent=1))
