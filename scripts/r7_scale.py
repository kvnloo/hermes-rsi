import json, collections, statistics as st
J = json.load(open("tracks/tokenomics/results/r7_join.json")); sess = J["sess"]
O = json.load(open("tracks/tokenomics/results/r7_outcomes.json"))
print("profiles", collections.Counter(v[0] for v in sess.values()))
print("source x profile", collections.Counter((v[0], v[1]) for v in sess.values()))
# placebo: evidence present => ~0 post calls?
for k, f in [("treat ev=1", lambda x: x["arm"] == "treat" and x["ev"] == 1), ("control ev=1", lambda x: x["arm"] == "control" and x["ev"] == 1)]:
    v = [x["post_calls"] for x in O if f(x)]
    print("placebo", k, len(v), "mean post", round(st.mean(v), 2), "nonzero", sum(1 for a in v if a))
K = [x for x in O if x["plat"] == "kanban" and x["model"] == "claude-opus-5-5"]
tot = sum(x["pre_calls"] + x["post_calls"] for x in K)
cov = [x for x in K if x["ev"] == 0]
extra = sum(x["post_calls"] for x in K if x["fired"] == 1)
print("kanban opus logged sessions", len(K), "evidence-missing", len(cov), "mean calls/session", round(tot / len(K), 1))
# cost at 100% coverage: would-fire share * 6.75 / calls per session
f = 12 / 12  # extra per fire from r7_cost
per = 6.75
share_cov = len(cov) / len(K)
print("would-fire share", round(share_cov, 3), "extra calls per covered session", round(share_cov * per, 2), "->", round(share_cov * per / (tot / len(K)), 4), "of calls/session at 100% treat; 50% live:", round(.5 * share_cov * per / (tot / len(K)), 4))
# tokens lower bound
tk = []
for x in K:
    if x["fired"] == 1:
        s = sess[x["sid"]]
        tk.append(x["post_calls"] * (s[6] + s[8]) / max(s[5], 1))  # (input+cache_read)/api_calls
print("fired kanban sessions tokens/fire lower-bound input-side", round(st.mean(tk)), "median", round(st.median(tk)))
