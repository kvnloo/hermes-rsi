"""Join labelled turns to Hermes session model/cost/tokens (read-only) and report
correction rate and cost by model. Usage: join_cost.py <work_dir>"""
import json, sqlite3, sys, collections
from pathlib import Path

work = Path(sys.argv[1])
turns = [json.loads(l) for l in open(work / "turns.jsonl")]
labels = json.load(open(work / "labels.json"))
cutoff = json.load(open(work / "harness.json"))["cutoff"]

sess = {}
for p in ("tek", "poteto", "pc"):
    c = sqlite3.connect(f"file:/Users/kvn/.hermes/profiles/{p}/state.db?mode=ro", uri=True)
    for sid, model, src, mc, inp, out, cr, cw, cost, ac in c.execute(
            "select id, model, source, message_count, input_tokens, output_tokens, cache_read_tokens, cache_write_tokens,"
            " coalesce(actual_cost_usd, estimated_cost_usd, 0), api_call_count from sessions"):
        sess[sid] = dict(profile=p, model=model, src=src, msgs=mc, tok=inp + out + cr + cw, cost=cost, calls=ac)

rows, miss = [], 0
for t in turns:
    if t["key"] not in labels or t["agent"] != "hermes":
        continue
    sid = t["sid"].split("hermes:", 1)[-1]
    s = sess.get(sid) or sess.get(t["sid"])
    if not s:
        miss += 1
        continue
    rows.append({**s, "y": labels[t["key"]], "test": t["started"] >= cutoff, "ntools": len(t["tools"]), "sid": sid})
print("hermes labelled turns joined:", len(rows), "unjoined:", miss)

def agg(keyf, rs):
    d = collections.defaultdict(list)
    for r in rs:
        d[keyf(r)].append(r)
    for k, v in sorted(d.items(), key=lambda kv: -len(kv[1])):
        sessions = {r["sid"]: r for r in v}
        n = len(v)
        print(f"  {str(k):28s} turns={n:5d} sessions={len(sessions):4d} corr={sum(r['y'] for r in v)/n:.3f} "
              f"cost/session={sum(r['cost'] for r in sessions.values())/len(sessions):7.2f} "
              f"cost/turn(session cost / turns in sample)={sum(r['cost'] for r in sessions.values())/n:6.2f} "
              f"tools/turn={sum(r['ntools'] for r in v)/n:5.1f}")

print("by model"); agg(lambda r: r["model"], rows)
print("by source"); agg(lambda r: r["src"], rows)
print("by profile"); agg(lambda r: r["profile"], rows)
print("by model x source (>=100 turns)")
agg(lambda r: (r["model"], r["src"]), rows)
json.dump(rows, open(work.parent.parent / "tracks/tokenomics/results/r1_joined.json", "w"))
