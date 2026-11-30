import json, sqlite3, collections
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r73_run.py").read().split("\n")
exec("\n".join(src[:62]))
assert abs(cut - 0.33588) < 1e-4, cut
fresh = rd(W / "r73_rows.jsonl.gz")
p = score(fresh)
fire = p >= cut
M = {}
for prof in sorted({r["profile"] for r in fresh}):
    c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro" % prof, uri=True)
    ids = {r["tcid"] for r in fresh if r["profile"] == prof and r["tool"] == "terminal"}
    for tcid, content in c.execute("select tool_call_id, content from messages where role='tool' and tool_call_id is not null and active=1"):
        if tcid in ids:
            try:
                j = json.loads(content)
                M[tcid] = isinstance(j, dict) and "approval" in j
            except Exception:
                M[tcid] = False
term = [i for i, r in enumerate(fresh) if r["tool"] == "terminal" and r["cls"] is None and r["tcid"] in M]
n_term_none = sum(1 for r in fresh if r["tool"] == "terminal" and r["cls"] is None)
F = [i for i in term if fire[i]]
B = [i for i in term if not fire[i]]
m = lambda idx: float(np.mean([M[fresh[i]["tcid"]] for i in idx]))
Sf, Sb = m(F), m(B)
sess = collections.defaultdict(lambda: [[], []])
for i in F:
    sess[fresh[i]["sid"]][0].append(M[fresh[i]["tcid"]])
for i in B:
    sess[fresh[i]["sid"]][1].append(M[fresh[i]["tcid"]])
keys = list(sess)
rng = np.random.default_rng(0)
bs, bf = [], []
for _ in range(2000):
    s = [sess[keys[k]] for k in rng.integers(0, len(keys), len(keys))]
    f = [x for a in s for x in a[0]]
    b = [x for a in s for x in a[1]]
    if f and b and np.mean(b) > 0:
        bs.append(np.mean(f) / np.mean(b))
        bf.append(np.mean(f))
res = dict(n_term_none=n_term_none, joined=len(term), F=len(F), B=len(B), F_marked=int(round(Sf * len(F))), B_marked=int(round(Sb * len(B))),
           S_f=Sf, S_b=Sb, lift=(Sf / Sb if Sb else None),
           S_f_ci=[float(np.percentile(bf, 2.5)), float(np.percentile(bf, 97.5))], lift_ci=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
           verdict=("KEEP" if (Sb and Sf >= 0.30 and Sf / Sb >= 2) else ("DROP" if Sf <= 0.10 else "INCONCLUSIVE")))
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r75_out.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
