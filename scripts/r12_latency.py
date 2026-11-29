"""r12: latency of the live predict path (in-process Bundle on frozen test turns; work dir only). See notes/r12_prereg.md.
Variant: ask embedding precomputed (as if encoded at pre_llm_call) so the gate encodes only the reply. Interleaved pairs."""
import sys, json, time, random, statistics as st
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/sidecar")
from rsi_sidecar import serve as S, model as M

work = Path("/Volumes/sandbox/tek/rsi-lab/work/tokenomics")
cut = json.loads((work / "harness.json").read_text())["cutoff"]
rows = [json.loads(l) for l in open(work / "turns.jsonl")]
test = [r for r in rows if r.get("started", "") >= cut]
random.seed(0); random.shuffle(test); test = test[:300]
t0 = time.perf_counter(); b = S.Bundle(work); cold = time.perf_counter() - t0
orig = M.encode
cache = {}


def enc_cached(texts):
    miss = [t for t in texts if t not in cache]
    if miss:
        for t, v in zip(miss, orig(miss)):
            cache[t] = v
    return np.stack([cache[t] for t in texts]).astype(np.float32)


def pct(a, q):
    a = sorted(a); return a[min(len(a) - 1, int(q * len(a)))]


def tools_of(r):
    return [x if isinstance(x, str) else x.get("name", "") for x in (r.get("tools") or [])]


def call(r):
    return b.predict(r["ask"], r["reply"], tools_of(r), [])


for r in test[:10]:
    call(r)
tb, tv, enc, mism = [], [], [], 0
for i, r in enumerate(test):
    ask = r["ask"][:1000]
    cache.clear(); cache[ask] = orig([ask])[0]          # precomputed off the gate path
    order = ("b", "v") if i % 2 == 0 else ("v", "b")      # alternate order within pair
    out = {}
    for k in order:
        M.encode = orig if k == "b" else enc_cached
        s = time.perf_counter(); out[k] = call(r); (tb if k == "b" else tv).append(time.perf_counter() - s)
    M.encode = orig
    s = time.perf_counter(); orig([ask, r["reply"][-1000:]]); enc.append(time.perf_counter() - s)
    a, c = out["b"], out["v"]
    mism += not (a["mode"] == c["mode"] and abs(a["p"] - c["p"]) < 1e-4 and a["quotes"] == c["quotes"])
d = [v - b_ for v, b_ in zip(tv, tb)]
res = {"n": len(test), "cold_load_s": cold,
       "base_ms": {str(q): pct(tb, q) * 1e3 for q in (.5, .95, .99, 1.0)},
       "var_ms": {str(q): pct(tv, q) * 1e3 for q in (.5, .95, .99, 1.0)},
       "encode_ms_median": st.median(enc) * 1e3, "predict_ms_median": st.median(tb) * 1e3,
       "mismatch": mism, "base_ge_5s": sum(x >= 5 for x in tb),
       "paired_median_saving_frac": -st.median([x / y for x, y in zip(d, tb)])}
print(json.dumps(res, indent=1))
json.dump(res, open("/Volumes/sandbox/tek/rsi-lab/tracks/tokenomics/results/r12_latency.json", "w"), indent=1)
