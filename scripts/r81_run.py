import hashlib, collections, json, re
import numpy as np
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r79_run.py").read().split("pos, ctrl = [], []")[0]
exec(src.replace('OUT = Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r79_out.json")', 'OUT=None'))
RES = Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results")


def head(r):
    c = HEAD.sub("", cmd_of(r).replace("\\n", "\n"), count=1).strip().split()
    return c[0].split("/")[-1] if c else ""


def toks(r):
    t = set(cmd_of(r).replace("\\n", "\n").split())
    a = full.get((r["profile"], r["tcid"])) or r["args"] or ""
    try:
        d = json.loads(a)
        if isinstance(d, dict):
            t |= {"@key:" + k for k in d}
    except Exception:
        pass
    return t


for r in rows:
    r["head"] = head(r) if r["tool"] == "terminal" else ""
    r["tok"] = toks(r) if r["tool"] == "terminal" else set()
par = lambda key: int(hashlib.md5(str(key).encode()).hexdigest(), 16) % 2
sess = collections.OrderedDict()
for i, r in enumerate(rows):
    sess.setdefault((r["profile"], r["sid"]), []).append(i)
fail, ctrl = [], []
seen = set()
for key, idxs in sess.items():
    for j, i in enumerate(idxs):
        r = rows[i]
        if r["tool"] != "terminal" or r["cls"] not in (None, "tool_timeout"):
            continue
        if r["cls"] == "tool_timeout":
            if key in seen:
                continue
            seen.add(key)
        nxt = None
        for k in range(j + 1, min(j + 4, len(idxs))):
            b = rows[idxs[k]]
            if b["cls"] is None and b["tool"] == "terminal" and b["head"] == r["head"]:
                nxt = b
                break
        if nxt is None:
            continue
        rec = dict(sess=key, par=par(key), head=r["head"], add=frozenset(nxt["tok"] - r["tok"]))
        (fail if r["cls"] == "tool_timeout" else ctrl).append(rec)
print("fail pairs", len(fail), "ctrl pairs", len(ctrl))
D = [p for p in fail if p["par"] == 0]
DC = [p for p in ctrl if p["par"] == 0]
cf = collections.Counter(t for p in D for t in p["add"])
cc = collections.Counter(t for p in DC for t in p["add"])
cand = []
for t, n in cf.items():
    if n >= 3:
        rf = n / len(D)
        rc = cc[t] / len(DC)
        if rf >= 2 * rc:
            cand.append((n, t, rf, rc))
cand.sort(reverse=True)
fam = [t for n, t, _, _ in cand[:10]]
json.dump(dict(fam=fam, cand=cand[:25], nD=len(D), nDC=len(DC)), open(RES / "r81_families.json", "w"), indent=1)
print("families", fam)
F = set(fam)


def share(P, C, sessions=None):
    cnt = collections.Counter(sessions) if sessions is not None else None
    w = (lambda s: 1) if cnt is None else (lambda s: cnt.get(s, 0))
    N = sum(w(p["sess"]) for p in P)
    if not N:
        return None
    f = sum(w(p["sess"]) * bool(p["add"] & F) for p in P) / N
    mix = collections.Counter()
    for p in P:
        mix[p["head"]] += w(p["sess"])
    cn = collections.Counter()
    cs = collections.Counter()
    for c in C:
        x = w(c["sess"])
        cn[c["head"]] += x
        cs[c["head"]] += x * bool(c["add"] & F)
    num = den = 0.0
    for h, m in mix.items():
        if cn[h] > 0:
            num += m * cs[h] / cn[h]
            den += m
    return f, (num / den if den else None), den / sum(mix.values())


Pc = [p for p in fail if p["par"] == 1]
Cc = [p for p in ctrl if p["par"] == 1]
base = share(Pc, Cc)
print("confirm", len(Pc), len(Cc), base)
rng = np.random.default_rng(1)
keys = sorted({p["sess"] for p in Pc} | {c["sess"] for c in Cc})
ds = []
for _ in range(500):
    s = [keys[i] for i in rng.integers(0, len(keys), len(keys))]
    x = share(Pc, Cc, s)
    if x and x[1] is not None:
        ds.append(x[0] - x[1])
ci = [float(np.percentile(ds, 2.5)), float(np.percentile(ds, 97.5))]
out = dict(nfail=len(Pc), nctrl=len(Cc), fail_share=base[0], ctrl_share=base[1], diff=base[0] - base[1], ci=ci, mix_cov=base[2], fam=fam)
json.dump(out, open(RES / "r81_out.json", "w"), indent=1)
print(out)
