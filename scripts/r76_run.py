import json, sqlite3, collections
src = open("/Volumes/sandbox/tek/rsi-lab/wt/failures/scripts/r73_run.py").read().split("\n")
exec("\n".join(src[:62]))
M = {}
for prof in sorted({r["profile"] for r in te}):
    c = sqlite3.connect("file:/Users/kvn/.hermes/profiles/%s/state.db?mode=ro" % prof, uri=True)
    ids = {r["tcid"] for r in te if r["profile"] == prof and r["tool"] == "terminal"}
    for tcid, content in c.execute("select tool_call_id, content from messages where role='tool' and tool_call_id is not null"):
        if tcid in ids:
            try:
                j = json.loads(content)
                a = j.get("approval") if isinstance(j, dict) else None
                M[(prof, tcid)] = (a is not None, str(a))
            except Exception:
                M[(prof, tcid)] = (False, "")
fire = pte >= cut
idx = [i for i, r in enumerate(te) if r["tool"] == "terminal" and r["cls"] is None and (r["profile"], r["tcid"]) in M]
mk = lambda i: M[(te[i]["profile"], te[i]["tcid"])][0]
F = [i for i in idx if fire[i]]
B = [i for i in idx if not fire[i]]
Sf = float(np.mean([mk(i) for i in F])); Sb = float(np.mean([mk(i) for i in B]))
sess = collections.defaultdict(lambda: [[], []])
for i in F: sess[te[i]["sid"]][0].append(mk(i))
for i in B: sess[te[i]["sid"]][1].append(mk(i))
keys = list(sess); rng = np.random.default_rng(0); bs, bf = [], []
for _ in range(2000):
    s = [sess[keys[k]] for k in rng.integers(0, len(keys), len(keys))]
    f = [x for a in s for x in a[0]]; b = [x for a in s for x in a[1]]
    if f and b and np.mean(b) > 0:
        bs.append(np.mean(f) / np.mean(b)); bf.append(np.mean(f))
marked = [i for i in idx if mk(i)]
auto = [i for i in marked if "auto-approved" in M[(te[i]["profile"], te[i]["tcid"])][1]]
user = [i for i in marked if "by the user" in M[(te[i]["profile"], te[i]["tcid"])][1]]
res = dict(joined=len(idx), F=len(F), B=len(B), F_marked=int(round(Sf * len(F))), B_marked=int(round(Sb * len(B))), S_f=Sf, S_b=Sb,
           lift=(Sf / Sb if Sb else None), S_f_ci=[float(np.percentile(bf, 2.5)), float(np.percentile(bf, 97.5))],
           lift_ci=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
           fire_rate_marked=float(np.mean([fire[i] for i in marked])), fire_rate_unmarked=float(np.mean([fire[i] for i in idx if not mk(i)])),
           n_marked=len(marked), n_auto=len(auto), n_user=len(user), n_other=len(marked) - len(auto) - len(user),
           fire_rate_auto=float(np.mean([fire[i] for i in auto])) if auto else None, fire_rate_user=float(np.mean([fire[i] for i in user])) if user else None,
           verdict=("KEEP" if (Sb and Sf >= 0.30 and Sf / Sb >= 2) else ("DROP" if Sf <= 0.10 else "INCONCLUSIVE")))
Path("/Volumes/sandbox/tek/rsi-lab/tracks/failures/results/r76_out.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
