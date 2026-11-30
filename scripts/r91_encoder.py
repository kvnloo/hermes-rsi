"""r91 (null model round, one unblock attempt for P13). Usage: r91_encoder.py fetch|verify OUT.json

Prereg (committed before the first run):
- fetch: anonymous download of all-MiniLM-L6-v2 into a lab HF_HOME succeeds or records the exact error.
- verify (separate process, HF_HUB_OFFLINE=1): the sidecar's own model.encode loads from that path, and 200
  seeded labelled turns (ask, reply, next) re-encoded match the cached work/velocity/emb.npz rows.
  OK = dim 384 AND min cosine >= 0.999. Anything else = FAILED.
- ~/.cache/huggingface presence is read before and after; this script must not create it.
No gate, split or label is changed; no forward-test or latency number is computed.
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

LAB = Path("/Volumes/sandbox/tek/rsi-lab")
WORK = LAB / "work/velocity"
HF = WORK / "hf_home"
mode, out_path = sys.argv[1], Path(sys.argv[2])
assert mode in ("fetch", "verify")
HOME_HF = Path.home() / ".cache/huggingface"


def present(p):
    try:
        os.stat(p)
        return "present"
    except OSError as e:
        return type(e).__name__


before = present(HOME_HF)
os.environ.update(
    HF_HOME=str(HF), SENTENCE_TRANSFORMERS_HOME=str(HF / "hub"), XDG_CACHE_HOME=str(HF / "xdg"),
    TORCH_HOME=str(HF / "torch"), TMPDIR=str(LAB / "tmp"), HF_HUB_DISABLE_TELEMETRY="1",
    HF_HUB_DISABLE_IMPLICIT_TOKEN="1", HF_HUB_OFFLINE="1" if mode == "verify" else "0")
os.environ.pop("HF_TOKEN", None)
os.environ.pop("HF_HUB_CACHE", None)

sys.path.insert(0, str(LAB / "wt/velocity/sidecar"))
import numpy as np  # noqa: E402

res = {"mode": mode, "utc": time.strftime("%FT%TZ", time.gmtime()), "HF_HOME": str(HF), "home_hf_before": before}
try:
    from rsi_sidecar import labels as L  # noqa: E402
    from rsi_sidecar import model as M  # noqa: E402
    from rsi_sidecar.sources import Turn  # noqa: E402

    dim = int(M.encode(["x"]).shape[1])
    res["load"], res["dim"] = "OK", dim
    if mode == "verify":
        lab = L.load(WORK / "labels.json")
        turns = {}
        for line in open(WORK / "turns.jsonl"):
            t = Turn.from_json(line)
            if t.key in lab:
                turns[t.key] = t
        z = np.load(WORK / "emb.npz")
        keys = z["keys"]
        idx = np.sort(np.random.default_rng(91).choice(len(keys), 200, replace=False))
        emb = M.embed_turns([turns[str(keys[i])] for i in idx])
        res["cached_rows"] = int(len(keys))
        for k in ("ask", "reply", "next"):
            a, b = emb[k], z[k][idx]
            na, nb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1)
            cos = (a * b).sum(1) / np.maximum(na * nb, 1e-12)
            res[k] = {"min_cos": float(cos.min()), "mean_cos": float(cos.mean()),
                      "max_abs_diff": float(np.abs(a - b).max())}
        res["verdict"] = "OK" if dim == 384 and min(res[k]["min_cos"] for k in ("ask", "reply", "next")) >= 0.999 else "FAILED"
except Exception as e:  # the exact error is the result
    res["load"] = "FAILED"
    res["error"] = f"{type(e).__name__}: {str(e)[:600]}"

files = [p for p in HF.rglob("*") if p.is_file() and not p.is_symlink()] if HF.exists() else []
res["bytes"] = sum(p.stat().st_size for p in files)
res["weights"] = {p.name: {"bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                  for p in HF.rglob("*") if p.is_file() and (p.stat().st_size > 10_000_000)}
res["snapshot_files"] = sorted(str(p.relative_to(HF)) for p in HF.rglob("snapshots/*/**/*") if not p.is_dir())
res["home_hf_after"] = present(HOME_HF)
out_path.write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
