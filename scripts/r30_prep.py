import json, random, os
R = "/Volumes/sandbox/tek/rsi-lab/"
order = json.load(open(R + "tracks/tokenomics/results/r29_order.json"))["order_keys"]
pool = [json.loads(l) for l in open(R + "work/p7/pool_order.jsonl")]
assert [t["key"] for t in pool] == order
lab = json.load(open(R + "work/p7/labels.json"))
assert set(lab) == set(order[:180])
open(R + "work/p7/turns.jsonl", "w").write("".join(json.dumps(t) + "\n" for t in pool[:300]))
fr = [json.loads(l) for l in open(R + "work/tokenomics/turns.jsonl")]
fl = json.load(open(R + "work/tokenomics/labels.json"))
h = sorted((t for t in fr if t["agent"] == "hermes" and t["key"] in fl), key=lambda t: t["key"])
random.Random(30).shuffle(h)
os.makedirs(R + "work/p7_drift", exist_ok=True)
open(R + "work/p7_drift/turns.jsonl", "w").write("".join(json.dumps(t) + "\n" for t in h[:60]))
json.dump(dict((t["key"], fl[t["key"]]) for t in h[:60]), open(R + "tracks/tokenomics/results/r30_frozen60.json", "w"))
print(len(h), sum(fl[t["key"]] for t in h[:60]) / 60)
