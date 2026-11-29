import json, math, sys
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/sidecar")
R = "/Volumes/sandbox/tek/rsi-lab/work/"
fl = json.load(open(R + "tokenomics/labels.json"))
ft = [json.loads(l) for l in open(R + "tokenomics/turns.jsonl")]
pool = [json.loads(l) for l in open(R + "p7/pool_order.jsonl")]
new = [json.loads(l) for l in open(R + "p7/turns.jsonl")]
nl = json.load(open(R + "p7/labels.json"))
print("frozen agents", {a: sum(1 for t in ft if t["agent"] == a) for a in {t["agent"] for t in ft}})
h = [t for t in ft if t["agent"] == "hermes" and t["key"] in fl]
print("frozen hermes labelled", len(h), "rate", sum(fl[t["key"]] for t in h) / len(h))
try:
    from rsi_sidecar import harness, labels as L
    d = harness.load(__import__("pathlib").Path(R + "tokenomics"), [__import__("rsi_sidecar.sources", fromlist=["Turn"]).Turn.from_json(json.dumps(t)) for t in ft], fl)
    print("harness attrs", [a for a in dir(d) if not a.startswith("_")][:30])
except Exception as e:
    print("harness load failed", repr(e))
fa = {t["ask"][:300] for t in ft}
fs = {t["sid"] for t in ft}
for name, S in (("pool", pool), ("first180", new)):
    print(name, len(S), "ask overlap", sum(1 for t in S if t["ask"][:300] in fa), "sid overlap", sum(1 for t in S if t["sid"] in fs))
k = sum(nl.values()); n = len(nl)
print("new", k, n, k / n)
