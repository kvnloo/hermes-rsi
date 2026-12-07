"""Regression tests verifying kvnloo/hermes-rsi#1 runner fixes across all 6 PR branches & all 19 specs.

Stdlib + numpy only (runs anywhere, even without torch/CUDA installed, by extracting the REAL
`train()` signatures directly from the git branches `jepa/jepa-v1..v6` and `exp/cuda-runner`).
"""
from __future__ import annotations

import ast
import inspect
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sidecar"))

from rsi_sidecar import queue_runner as QR  # noqa: E402

LEGACY_DEFAULTS = {
    "epochs": 30,
    "nce_weight": 1.0,
    "temperature": 0.07,
    "hidden": 768,
    "head": 256,
    "depth": 1,
    "k": 8,
    "lr": 0.001,
    "weight_decay": 0.0001,
}

# Exact 19 queued specs from kvnloo/hermes-rsi#1 HILLCLIMB-2026-11-29
QUEUED_19_SPECS: list[tuple[str, str, dict]] = [
    ("origin/jepa/jepa-v1", "vicreg", {**LEGACY_DEFAULTS}),
    ("origin/jepa/jepa-v1", "vicreg", {**LEGACY_DEFAULTS, "vicreg_var_weight": 2.0}),
    ("origin/jepa/jepa-v1", "vicreg", {**LEGACY_DEFAULTS, "vicreg_cov_weight": 2.0}),
    ("origin/jepa/jepa-v2", "sigreg", {**LEGACY_DEFAULTS}),
    ("origin/jepa/jepa-v2", "sigreg", {**LEGACY_DEFAULTS, "sigreg_weight": 2.0}),
    ("origin/jepa/jepa-v2", "sigreg", {**LEGACY_DEFAULTS, "sigreg_num_slices": 512}),
    ("origin/jepa/jepa-v3", "ema", {**LEGACY_DEFAULTS}),
    ("origin/jepa/jepa-v3", "ema", {**LEGACY_DEFAULTS, "ema_momentum": 0.999}),
    ("origin/jepa/jepa-v3", "ema", {**LEGACY_DEFAULTS, "ema_projection_dim": 256}),
    ("origin/jepa/jepa-v4", "rollout", {**LEGACY_DEFAULTS}),
    ("origin/jepa/jepa-v4", "rollout", {**LEGACY_DEFAULTS, "rollout_k": 5}),
    ("origin/jepa/jepa-v4", "rollout", {**LEGACY_DEFAULTS, "rollout_mask_prob": 0.5}),
    ("origin/jepa/jepa-v5", "nce_arch", {**LEGACY_DEFAULTS, "arch": "deep"}),
    ("origin/jepa/jepa-v5", "nce_arch", {**LEGACY_DEFAULTS, "arch": "wide"}),
    ("origin/jepa/jepa-v5", "nce_arch", {**LEGACY_DEFAULTS, "arch": "residual"}),
    ("origin/jepa/jepa-v6", "hardneg", {**LEGACY_DEFAULTS}),
    ("origin/jepa/jepa-v6", "hardneg", {**LEGACY_DEFAULTS, "hardneg_beta": 2.0}),
    ("origin/jepa/jepa-v6", "cosine", {**LEGACY_DEFAULTS}),
    ("origin/jepa/jepa-v6", "cosine", {**LEGACY_DEFAULTS, "cosine_weight": 2.0}),
]


def _branch_train_stub(branch: str):
    """Build a real Python callable whose inspect.signature matches `branch:sidecar/rsi_sidecar/model.py:train`."""
    src = subprocess.check_output(["git", "-C", str(REPO), "show", f"{branch}:sidecar/rsi_sidecar/model.py"], text=True)
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "train":
            args = [a.arg for a in node.args.args]
            kwonly = [f"{a.arg}=None" for a in node.args.kwonlyargs]
            sig_src = f"def train({', '.join(args)}, *, {', '.join(kwonly)}):\n    return locals()\n"
            ns: dict = {}
            exec(sig_src, ns)  # noqa: S102
            return ns["train"]
    raise AssertionError(f"train() not found in {branch}")


class QueueRunnerTest(unittest.TestCase):
    def test_all_19_queued_specs_match_exact_git_branch_signatures(self):
        cache = {}
        for branch, objective, hparams in QUEUED_19_SPECS:
            with self.subTest(branch=branch, objective=objective, hparams=hparams):
                if branch not in cache:
                    cache[branch] = _branch_train_stub(branch)
                train_fn = cache[branch]
                filtered, dropped = QR.filter_train_kwargs(train_fn, hparams, objective=objective)
                # Confirm invoking the branch's EXACT signature succeeds with zero TypeError
                bound = train_fn(None, None, objective=objective, seed=0, **filtered)
                self.assertEqual(bound["objective"], objective)
                self.assertEqual(
                    set(dropped),
                    {"depth", "head", "hidden", "k", "lr", "weight_decay"},
                )

    def test_non_default_unsupported_hparam_fails_closed(self):
        v1_train = _branch_train_stub("origin/jepa/jepa-v1")
        bad = {**LEGACY_DEFAULTS, "hidden": 1536}
        with self.assertRaisesRegex(ValueError, "non-default hparams"):
            QR.filter_train_kwargs(v1_train, bad, objective="vicreg")

    def test_nce_arch_requires_arch_and_blocks_arch_on_mse(self):
        v5_train = _branch_train_stub("origin/jepa/jepa-v5")
        with self.assertRaisesRegex(ValueError, "requires an explicit 'arch'"):
            QR.filter_train_kwargs(v5_train, LEGACY_DEFAULTS, objective="nce_arch")
        with self.assertRaisesRegex(ValueError, "only valid for objective='nce_arch'"):
            QR.filter_train_kwargs(v5_train, {**LEGACY_DEFAULTS, "arch": "deep"}, objective="mse")

    def test_cuda_runner_branch_keeps_all_width_depth_hparams(self):
        cuda_train = _branch_train_stub("origin/exp/cuda-runner")
        hp = {**LEGACY_DEFAULTS, "hidden": 1536, "head": 512, "depth": 2, "lr": 3e-4}
        filtered, dropped = QR.filter_train_kwargs(cuda_train, hp, objective="mse")
        self.assertEqual(dropped, [])
        self.assertEqual(filtered["hidden"], 1536)
        self.assertEqual(filtered["depth"], 2)

    def test_configure_device_prefers_cuda_over_mps_and_cpu(self):
        fake_model = SimpleNamespace(DEV="cpu")
        fake_torch = SimpleNamespace(
            cuda=SimpleNamespace(is_available=lambda: True),
            backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: True)),
        )
        dev = QR.configure_device(fake_model, torch_mod=fake_torch)
        self.assertEqual(dev, "cuda")
        self.assertEqual(fake_model.DEV, "cuda")

    def test_evaluate_spec_rollout_uses_rollout_features_and_evaluates_t1(self):
        rng = np.random.default_rng(7)
        n, d = 24, 8
        ask = rng.standard_normal((n, d)).astype(np.float32)
        reply = rng.standard_normal((n, d)).astype(np.float32)
        nxt = rng.standard_normal((n, d)).astype(np.float32)
        tools = np.zeros((n, 4), dtype=np.float32)
        turns = [SimpleNamespace(sid=f"s{i // 6}", key=f"k{i}") for i in range(n)]
        y = np.array([1 if i % 2 == 0 else 0 for i in range(n)], dtype=int)
        test = np.array([i >= 16 for i in range(n)], dtype=bool)
        data = SimpleNamespace(
            turns=turns,
            y=y,
            test=test,
            emb={"ask": ask, "reply": reply, "next": nxt},
            tools=tools,
            base=np.hstack([ask, reply, tools]),
        )

        seen_shapes = []

        def fake_rollout_features(ts, emb, k=3):
            self.assertIn("p_ask", emb)
            slot_dim = 3 * emb["ask"].shape[1] + 1
            return np.zeros((len(ts), data.base.shape[1] + k * slot_dim + 3), dtype=np.float32)

        def fake_train(x, target, *, objective="nce", epochs=30, nce_weight=1.0, temperature=0.07,
                       seed=0, rollout_k=3, rollout_mask_prob=0.3, rollout_slot_dim=25):
            seen_shapes.append((x.shape, rollout_k, rollout_slot_dim, objective))
            return SimpleNamespace(predict=lambda x_in: np.ones((len(x_in), d), dtype=np.float32))

        fake_model = SimpleNamespace(
            DEV="cpu",
            CorrectionClassifier=SimpleNamespace(fit=lambda emb, y_tr: (lambda q: np.full(len(q), 0.25, dtype=np.float32))),
            train=fake_train,
        )
        fake_harness = SimpleNamespace(
            K_RETRIEVE=2,
            N_MODES=2,
            unit=lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-8),
        )
        fake_torch = SimpleNamespace(
            cuda=SimpleNamespace(is_available=lambda: True),
            backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: False)),
        )
        spec = {
            "name": "30-rollout-v4-k5",
            "objective": "rollout",
            "hparams": {**LEGACY_DEFAULTS, "rollout_k": 5},
            "seeds": [0, 1],
        }
        res = QR.evaluate_spec(
            data,
            fake_model,
            fake_harness,
            spec,
            torch_mod=fake_torch,
            rollout_mod=SimpleNamespace(rollout_features=fake_rollout_features),
        )
        self.assertEqual(res["device"], "cuda")
        self.assertEqual(res["applied_hparams"]["rollout_k"], 5)
        self.assertEqual(res["applied_hparams"]["rollout_slot_dim"], 3 * d + 1)
        expected_width = data.base.shape[1] + 5 * (3 * d + 1) + 3
        self.assertEqual(res["feature_shape"], [n, expected_width])
        self.assertEqual(len(seen_shapes), 2)
        self.assertTrue(np.isfinite(res["T1_retrieval"]["mean_cosine"]))


if __name__ == "__main__":
    unittest.main()
