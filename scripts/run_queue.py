#!/usr/bin/env python3
"""Drop-in fixed queue runner for groot (`/mnt/zer0models/hermes-rsi-exp/bin/run_queue.py`).

Fixes all 4 integration failures on kvnloo/hermes-rsi#1:
  - Signature-filtered hparams (drops only default-valued legacy kwargs; fails closed on unsupported overrides).
  - CUDA-first device setup on PR branches that only check MPS/CPU.
  - Causal `rollout_features` construction for PR #6 (`objective="rollout"`).
  - Isolated target-arm evaluation so PR #7 (`objective="nce_arch"`, mandatory `arch`) never collides with legacy arms.

Usage:
  python3 scripts/run_queue.py --spec path/to/spec.json --work /mnt/zer0models/hermes-rsi-exp/work
  python3 scripts/run_queue.py --dry-check-spec path/to/spec.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SIDECAR = ROOT / "sidecar"
if str(SIDECAR) not in sys.path:
    sys.path.insert(0, str(SIDECAR))

from rsi_sidecar import queue_runner as QR  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Signature-aware, CUDA-first JEPA hill-climb runner")
    ap.add_argument("--spec", required=True, help="Path to JSON experiment spec")
    ap.add_argument("--work", help="Work directory containing frozen harness.json and emb.npz")
    ap.add_argument("--device", default=None, help="Explicit device override (cuda|mps|cpu)")
    ap.add_argument("--dry-check", action="store_true", help="Validate spec hparams against rsi_sidecar.model.train without running")
    args = ap.parse_args(argv)

    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    if args.dry_check:
        from rsi_sidecar import model as M
        filtered, dropped = QR.filter_train_kwargs(M.train, spec.get("hparams") or {}, objective=spec.get("objective"))
        print(json.dumps({
            "ok": True,
            "name": spec.get("name"),
            "objective": spec.get("objective"),
            "applied_hparams": filtered,
            "dropped_legacy_defaults": dropped,
        }, indent=2, sort_keys=True))
        return 0

    if not args.work:
        ap.error("--work is required unless --dry-check is passed")

    from rsi_sidecar import harness as H
    from rsi_sidecar import model as M
    from rsi_sidecar import sources as S

    work = Path(args.work)
    turns = S.load_turns(work)
    labels = json.loads((work / "labels.json").read_text(encoding="utf-8"))
    data = H.load(work, turns, labels)
    result = QR.evaluate_spec(data, M, H, spec, preferred_device=args.device)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
