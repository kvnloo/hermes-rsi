# post hoc (labelled): why does the signature parse fail, and does args length differ missed vs caught
import json
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r71_run.py").read().split("ap = cls ==")[0]
exec(compile(src, "r71_head", "exec"))
ap = cls == "approval_timeout"


def pf(r):
    try:
        json.loads(r["args"])
        return False
    except Exception:
        return True


L = np.array([len(r["args"]) for r in rr])
P = np.array([pf(r) for r in rr])
cd = np.array(["cd " in r["args"][:40] for r in rr])
out = {}
for n, m in (("caught", ap & fire), ("missed", ap & ~fire)):
    out[n] = {"n": int(m.sum()), "parse_fail": float(P[m].mean()), "median_len": float(np.median(L[m])), "cd_in_first40": float(cd[m].mean())}
out["all_rows_parse_fail"] = float(P.mean())
out["max_len"] = int(L.max())
out["n_at_max_len"] = int((L == L.max()).sum())
print(json.dumps(out, indent=1))
json.dump(out, open("/Volumes/sandbox/tek/rsi-lab/wt/failures/results/r71_post.json", "w"), indent=1)
