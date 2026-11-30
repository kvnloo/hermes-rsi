s = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r61_run.py").read()
head = s.split('evalwin("r60_primary", r60)')[0]
tail = '''
evalwin("r60_primary", r60)
assert abs(res["r60_primary"]["recall_at_cut"] - 0.685) < 0.002 and res["r60_primary"]["hits"] == 213 and abs(res["r60_primary"]["fire_rate"] - 0.0718) < 0.0005, res["r60_primary"]
assert abs(cut - 0.33588) < 1e-4, cut
print("preflight ok", flush=True)
import hashlib as H
out = W / "r73_rows.jsonl.gz"
r60max = max(r["started"] for r in r60)
if not out.exists():
    fr = []
    for p in ("tek", "poteto", "pc"):
        fr += T.extract(str(Path.home() / ".hermes/profiles" / p / "state.db"), p)
    fr = sorted((r for r in fr if r["started"] > r60max and r["ts"] <= time.time() - 3600), key=lambda r: r["ts"])
    with gzip.open(out, "wt") as f:
        for r in fr:
            f.write(json.dumps(r) + "\\n")
res["r73_sha"] = H.sha256(out.read_bytes()).hexdigest()[:16]
fresh = rd(out)
f = first(fresh)
nfp = int(f.sum())
print("fresh calls", len(fresh), "first-pos", nfp, flush=True)
if nfp >= 150:
    evalwin("r73_fresh", fresh)
    fire = score(fresh) >= cut
    cls = np.array([r["cls"] or "" for r in fresh])
    m = f & ~np.isin(cls, ["kevin_header", "timer_guard"])
    res["r73_seen_only"] = {"first_pos": int(m.sum()), "hits": int(fire[m].sum()), "recall": float(fire[m].mean())}
    res["r73_per_class"] = {c: {"n": int((f & (cls == c)).sum()), "recall": float(fire[f & (cls == c)].mean())} for c in sorted(set(cls) - {""})}
else:
    res["r73_fresh"] = {"gate": "FAIL <150", "first_pos": nfp}
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r73_out.json").write_text(json.dumps(res, indent=1))
print(json.dumps({k: v for k, v in res.items() if k != "r60_primary"}, indent=1))
'''
open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r73_run.py", "w").write(head + tail)
