import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/sidecar")
from rsi_sidecar import serve as S
from sklearn.metrics import roc_auc_score as A
work = Path("/Volumes/sandbox/tek/rsi-lab/work/tokenomics")
cut = json.loads((work / "harness.json").read_text())["cutoff"]
lab = json.loads((work / "labels.json").read_text())
rows = [json.loads(l) for l in open(work / "turns.jsonl")]
b = S.Bundle(work)
def tl(r): return [x if isinstance(x, str) else x.get("name", "") for x in (r.get("tools") or [])]
for name, f in (("all-agents test", lambda r: True), ("hermes", lambda r: r["agent"] == "hermes"), ("non-hermes", lambda r: r["agent"] != "hermes")):
    t = [r for r in rows if r.get("started", "") >= cut and r["key"] in lab and f(r)]
    p = [b.predict(r["ask"], r["reply"], tl(r), [])["p"] for r in t]
    y = [lab[r["key"]] for r in t]
    print(name, len(t), "AUC", A(y, p))
