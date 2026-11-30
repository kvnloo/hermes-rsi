exec(open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r81_run.py").read())
F = {"@key:timeout", "@key:background", "@key:notify"}
base = share(Pc, Cc)
ds = []
for _ in range(500):
    s = [keys[i] for i in rng.integers(0, len(keys), len(keys))]
    x = share(Pc, Cc, s)
    if x and x[1] is not None:
        ds.append(x[0] - x[1])
print("key-only head-matched: fail %.3f ctrl %.3f diff %.3f CI %.3f..%.3f" % (base[0], base[1], base[0] - base[1], np.percentile(ds, 2.5), np.percentile(ds, 97.5)))
# survivors: re-timeout rate by key added, all halves, any next same-head terminal call within 3
rt = collections.Counter()
vals = collections.Counter()
seen2 = set()
for key, idxs in sess.items():
    for j, i in enumerate(idxs):
        r = rows[i]
        if r["tool"] != "terminal" or r["cls"] != "tool_timeout" or key in seen2:
            continue
        seen2.add(key)
        for k in range(j + 1, min(j + 4, len(idxs))):
            b = rows[idxs[k]]
            if b["tool"] == "terminal" and b["head"] == r["head"]:
                added = bool((b["tok"] - r["tok"]) & F)
                rt[(added, b["cls"] == "tool_timeout")] += 1
                if added:
                    try:
                        d = json.loads(full.get((b["profile"], b["tcid"])) or "")
                        vals[tuple((kk, d.get(kk)) for kk in ("timeout", "background", "notify") if kk in d)] += 1
                    except Exception:
                        vals["unparsed"] += 1
                break
print("(key added, retimeout) counts", dict(rt))
print("values", vals.most_common(10))
