"""r111: arithmetic only. Unlabelled tek turns in the p7 seed-29 pool, their sessions, and optimistic power
for "shipped T3 AUC CI lower > 0.5" at a true AUC of 0.554 (the frozen-test point estimate).
usage: python -I r111_power.py <work_root> <count.json> <out.json>"""
import json, math, os, sqlite3, sys
from pathlib import Path

root = Path(sys.argv[1])
cnt = json.load(open(sys.argv[2]))
c = sqlite3.connect("file:" + os.path.expanduser("~/.hermes/profiles/tek/state.db") + "?mode=ro&immutable=1", uri=True)
tek = {r[0] for r in c.execute("select id from sessions")}
pool = [json.loads(l) for l in open(root / "p7/pool_order.jsonl")]
done = {json.loads(l)["key"] for l in open(root / "p7/turns.jsonl")}
pt = [r for r in pool if r["sid"] in tek]
new = [r for r in pt if r["key"] not in done]
old = [r for r in pt if r["key"] in done]
s_new, s_old = {r["sid"] for r in new}, {r["sid"] for r in old}
se300 = cnt["se_at_300"]
Phi = lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2)))
power = lambda n: Phi((0.554 - 0.5) / (se300 * math.sqrt(300 / n)) - 1.96)
res = {"tek_pool": len(pt), "tek_labelled": len(old), "tek_unlabelled": len(new),
       "sessions_unlabelled": len(s_new), "sessions_unlabelled_unseen": len(s_new - s_old),
       "turns_in_unseen_sessions": sum(r["sid"] not in s_old for r in new),
       "batches_to_exhaust": math.ceil(len(new) / 60), "rounds_to_exhaust": math.ceil(len(new) / 180),
       "power_unlabelled_only": power(len(new)), "power_all_tek_incl_seen": power(len(pt)),
       "power_one_round_180": power(180)}
# lower bracket: SE scales with sessions (r33 CI is a session bootstrap over 129 sessions)
power_s = lambda s: Phi((0.554 - 0.5) / (se300 * math.sqrt(129 / s)) - 1.96)
res.update(power_unlabelled_only_by_sessions=power_s(len(s_new)),
           sessions_all_tek=len(s_new | s_old), power_all_tek_by_sessions=power_s(len(s_new | s_old)),
           power_r33_second_look_650=power(650))
Path(sys.argv[3]).write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
