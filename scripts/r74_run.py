import gzip, json, collections
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r73_run.py").read().split("\n")
exec("\n".join(src[:62]))  # frozen r61 fit + cut (r73 lines 1-62)
assert abs(cut - 0.33588) < 1e-4, cut
fresh = rd(W / "r73_rows.jsonl.gz")


def tool_table(rows):
    p = score(rows)
    f = first(rows)
    fire = p >= cut
    t = collections.defaultdict(lambda: dict(calls=0, fires=0, pos_fires=0, firstpos=0, hits=0))
    for r, fi, ff, fp in zip(rows, fire, f, p):
        d = t[r["tool"]]
        d["calls"] += 1
        d["fires"] += int(fi)
        d["pos_fires"] += int(fi and r["cls"] is not None)
        d["firstpos"] += int(ff)
        d["hits"] += int(ff and fi)
    return t, fire, f


t60, _, f60_ = tool_table(r60)
tot_fp60 = sum(d["firstpos"] for d in t60.values())
suppress = sorted(k for k, d in t60.items() if d["fires"] >= 20 and d["pos_fires"] / d["fires"] < 0.15 and d["firstpos"] / tot_fp60 < 0.05)
tf, fire, f = tool_table(fresh)
keepm = np.array([r["tool"] not in suppress for r in fresh])
fire2 = fire & keepm
y = np.array([r["cls"] is not None for r in fresh])
res = {"suppress_tools": suppress,
       "r60_table": {k: v for k, v in t60.items()},
       "fresh_table": {k: v for k, v in tf.items()},
       "fires_before": int(fire.sum()), "fires_after": int(fire2.sum()),
       "reduction": float(1 - fire2.sum() / fire.sum()),
       "recall_before": float(fire[f].mean()), "recall_after": float(fire2[f].mean()),
       "precision_before": float((fire & y).sum() / fire.sum()), "precision_after": float((fire2 & y).sum() / max(1, fire2.sum())),
       "first_pos": int(f.sum())}
res["recall_loss"] = res["recall_before"] - res["recall_after"]
res["verdict_by_prereg"] = "KEEP" if res["reduction"] >= 0.25 and res["recall_loss"] <= 0.05 else "DROP"
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r74_out.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
