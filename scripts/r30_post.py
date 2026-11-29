import json, math, hashlib
R = "/Volumes/sandbox/tek/rsi-lab/"
fz = json.load(open(R + "tracks/tokenomics/results/r30_frozen60.json"))
nw = json.load(open(R + "work/p7_drift/labels.json"))
ks = list(fz)
agree = sum(fz[k] == nw[k] for k in ks) / len(ks)
rf = sum(fz[k] for k in ks) / len(ks)
rn = sum(nw[k] for k in ks) / len(ks)
b01 = sum(fz[k] == 0 and nw[k] == 1 for k in ks)
b10 = sum(fz[k] == 1 and nw[k] == 0 for k in ks)
def wilson(x, n, z=1.96):
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(c - h, 3), round(c + h, 3)
p7 = json.load(open(R + "work/p7/labels.json"))
bak = json.load(open(R + "work/p7/labels.bak180.json"))
assert all(p7[k] == v for k, v in bak.items()) and len(p7) == 300
x = sum(p7.values())
x2 = sum(v for k, v in p7.items() if k not in bak)
out = dict(agree=agree, rate_frozen=rf, rate_new=rn, frozen0_new1=b01, frozen1_new0=b10,
           cum300=[x, 300, x / 300, wilson(x, 300)], batch23=[x2, 120, x2 / 120, wilson(x2, 120)],
           md5={f: hashlib.md5(open(R + "work/tokenomics/" + f, "rb").read()).hexdigest() for f in ("labels.json", "harness.json", "turns.jsonl")})
print(json.dumps(out, indent=1))
json.dump(out, open(R + "tracks/tokenomics/results/r30_out.json", "w"))
