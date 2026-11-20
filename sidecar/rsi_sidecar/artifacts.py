"""Fit the deployed model on every labeled turn and export a versioned bundle.

models/<version>/
  model.pt       WorldModel state + input dim
  bank.npz       past corrections: next-message embedding, failure mode
  bank.json      the quoted text of each past correction (local only, never sent anywhere)
  modes.json     failure modes: size, exemplars, the evidence that would have prevented them
  readout.npz    correction classifier (on a human message) + gate logistic (on the turn)
  card.json      harness numbers for this bundle, data counts, tool vocab
current.json     {"version": ...}, switched only when the new bundle retains (see retain())
"""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression

from . import harness as H
from . import model as M

RETAIN_TOLERANCE = 0.005  # about one seed sd of T1; a smaller drop is noise, not a regression


EVIDENCE_KINDS = ("run", "visual", "lookup")  # what kind of observation would have prevented the correction


def _guidance(modes: list[dict]) -> dict[int, dict]:
    """One LLM call: per failure mode, the evidence to gather before stopping, and its kind."""
    body = "\n\n".join(f"### mode={m['id']}\n" + "\n".join(f"- {q}" for q in m["exemplars"]) for m in modes)
    prompt = ("Each mode below groups messages a user sent to correct a coding agent. For each mode, give:\n"
              "- guidance: ONE imperative sentence (max 25 words) naming the concrete check the agent should run "
              "before declaring done, so this correction would not be needed;\n"
              "- evidence: which kind of observation that check is, one of: run (execute code, tests, commands, "
              "benchmarks), visual (screenshot or look at the rendered UI/image/device), lookup (read history, repo, "
              "docs or config to confirm scope).\n"
              'Reply with ONLY a JSON object: {"<mode id>": {"guidance": "...", "evidence": "run"}, ...}.'
              f"\n\n{body}")
    with tempfile.NamedTemporaryFile("w", suffix=".prompt", delete=False) as f:
        f.write(prompt)
    try:
        p = subprocess.run(["hermes", "chat", "--query-file", f.name, "--oneshot", "-Q", "--ignore-rules", "-t", "memory",
                            "--max-turns", "1", "--source", "tool"], capture_output=True, text=True, timeout=300)
        m = re.search(r"\{.*\}", p.stdout, re.S)
        out = {}
        for k, v in (json.loads(m.group(0)).items() if m else ()):
            kind = v.get("evidence") if v.get("evidence") in EVIDENCE_KINDS else "run"
            out[int(k)] = {"guidance": str(v.get("guidance", "")), "evidence": kind}
        return out
    except Exception:
        return {}
    finally:
        Path(f.name).unlink(missing_ok=True)


def export(work: Path, d: H.Data, report: dict, *, arm: str = "jepa-nce+hist") -> Path:
    version = time.strftime("%Y%m%d-%H%M%S")
    out = work / "models" / version
    out.mkdir(parents=True)
    y = d.y
    clf = M.CorrectionClassifier.fit(d.emb["next"], y)
    hist = M.history_features(d.turns, clf(d.emb["ask"]))
    x = np.hstack([d.base, hist]) if arm.endswith("+hist") else d.base
    wm = M.train(x, d.emb["next"], objective="nce" if "nce" in arm else "mse")
    torch.save({"state": wm.state_dict(), "in_dim": x.shape[1], "arm": arm}, out / "model.pt")

    bank = np.where(y == 1)[0]
    nxt = H.unit(d.emb["next"][bank])
    km = KMeans(H.N_MODES, n_init=10, random_state=0).fit(nxt)
    np.savez(out / "bank.npz", emb=nxt.astype(np.float32), mode=km.labels_, centers=H.unit(km.cluster_centers_).astype(np.float32))
    (out / "bank.json").write_text(json.dumps([d.turns[i].next[:300] for i in bank]))
    modes = []
    for c in range(H.N_MODES):
        members = np.where(km.labels_ == c)[0]
        near = members[np.argsort(-(nxt[members] @ H.unit(km.cluster_centers_[c])))[:6]]
        modes.append({"id": c, "size": int(len(members)), "exemplars": [d.turns[bank[i]].next[:160] for i in near]})
    guidance = _guidance(modes)
    fallback = {"guidance": "Run the changed code or open the changed result and confirm it does what was asked.", "evidence": "run"}
    for m in modes:
        m.update(guidance.get(m["id"]) or fallback)
    (out / "modes.json").write_text(json.dumps(modes, indent=1))

    lat = wm.predict(x)
    gate = LogisticRegression(C=0.3, max_iter=4000, class_weight="balanced").fit(np.hstack([x, lat]), y)
    np.savez(out / "readout.npz", clf_coef=clf.coef, clf_bias=clf.bias, gate_coef=gate.coef_[0], gate_bias=gate.intercept_[0])
    vocab = M.tool_vocab(d.turns)
    (out / "card.json").write_text(json.dumps({"version": version, "arm": arm, "encoder": M.ENCODER, "tool_vocab": vocab,
                                               "turns": len(d.turns), "corrections": int(len(bank)), "harness": report}, indent=1))
    return out


def retain(work: Path, new: Path, arm: str) -> tuple[bool, str]:
    """Switch current.json to `new` unless it retrieves worse than the current bundle (T1 mean)."""
    pointer = work / "current.json"
    new_t1 = json.loads((new / "card.json").read_text())["harness"]["T1_retrieval"][arm][0]
    if pointer.exists():
        cur = work / "models" / json.loads(pointer.read_text())["version"]
        card = json.loads((cur / "card.json").read_text())
        cur_t1 = card["harness"]["T1_retrieval"][card["arm"]][0]
        if new_t1 < cur_t1 - RETAIN_TOLERANCE:
            return False, f"kept {cur.name}: new T1 {new_t1:.3f} < current {cur_t1:.3f}"
    pointer.write_text(json.dumps({"version": new.name}))
    return True, f"retained {new.name} (T1 {new_t1:.3f})"
