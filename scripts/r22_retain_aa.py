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

# POST HOC (after advisor review; not in prereg): the shipped gate compares the 3-seed (0,1,2) MEAN
# (harness.run per-seed mean; card T1[0]), with fixed seeds, so same-data retrain is deterministic.
tm = [sum(c) / 3 for c in itertools.combinations(a, 3)]
tp = [(c, n) for c, n in itertools.product(range(len(tm)), repeat=2) if c != n]
LIVE = 0.22886409362157187  # work/velocity/models/20261120-014223 card jepa-mse T1 mean
loso = {}
for k in range(5):
    s = [x for i, x in enumerate(a) if i != k]
    loso[str(k)] = sum(s[n] < s[c] - TOL for c, n in itertools.permutations(range(4), 2)) / 12
post = {"triple_means": tm, "triple_mean_sd": st.stdev(tm),
        "triple_aa_reject_overlapping_triples": sum(tm[n] < tm[c] - TOL for c, n in tp) / len(tp),
        "loso_aa_rate_by_dropped_seed": loso,
        "live_card_t1_mean": LIVE, "live_floor": LIVE - TOL,
        "single_seeds_below_live_floor": sum(x < LIVE - TOL for x in a)}
json.dump(post, open(R + "r22_post.json", "w"), indent=1)
print(json.dumps(post, indent=1))
