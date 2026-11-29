"""r14: recompute the train-only -> shipped mode map cosines (KMeans only, deterministic)."""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Volumes/sandbox/tek/rsi-lab/wt/tokenomics/sidecar")
from rsi_sidecar import harness as H, __main__ as CLI, labels as L
from sklearn.cluster import KMeans
work = Path("/Volumes/sandbox/tek/rsi-lab/work/tokenomics")
d = H.load(work, CLI.turns_of(work), L.load(work / "labels.json"))
tr = ~d.test
ver = json.loads((work / "current.json").read_text())["version"]
sh = np.load(work / "models" / ver / "bank.npz")["centers"]
bank = np.where(tr & (d.y == 1))[0]
km = KMeans(H.N_MODES, n_init=10, random_state=0).fit(H.unit(d.emb["next"])[bank])
c = H.unit(km.cluster_centers_) @ sh.T
print("map", c.argmax(1).tolist())
print("cos", np.round(c.max(1), 3).tolist())
