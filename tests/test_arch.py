"""Offline CPU tests for V5, including a frozen pre-V5 reference implementation."""
import contextlib
import io
import json
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))

try:
    import numpy as np
    import torch
    from torch import nn
    from torch.nn import functional as F
    from jepa_anything_core import OrthogonalFactorProjection, jepa_anything_objective
except ImportError:
    HAVE_DEPS = False
else:
    HAVE_DEPS = True
    from rsi_sidecar import arch as A
    from rsi_sidecar import model as M


if HAVE_DEPS:
    class LegacyWorldModel(nn.Module):
        """Constructor, forward and predict from main at 1fb9c0c."""
        def __init__(self, in_dim, k=8):
            super().__init__()
            self.in_dim, self.k, self.r = in_dim, k, 384 // k
            self.encoder = nn.Sequential(nn.Linear(in_dim, 768), nn.GELU(), nn.Linear(768, 384))
            self.heads = nn.ModuleList(nn.Sequential(nn.Linear(384, 256), nn.GELU(), nn.Linear(256, self.r)) for _ in range(k))
            self.opf = OrthogonalFactorProjection(384, k, learnable=True, orthogonality_mode="qr_init",
                                                  initial_basis=torch.randn(k, self.r, 384))

        def forward(self, x):
            s = self.encoder(x)
            return s, torch.stack([h(s) for h in self.heads], dim=-2)

        @torch.no_grad()
        def predict(self, x):
            self.eval()
            X = torch.tensor(x, device=next(self.parameters()).device)
            return torch.cat([self.opf.compose(self(X[i:i + 4096])[1]) for i in range(0, len(X), 4096)]).cpu().numpy()


    def legacy_train(x, target, objective, seed):
        """Unchanged pre-V5 loop with two epochs on CPU."""
        torch.manual_seed(seed)
        wm = LegacyWorldModel(x.shape[1])
        opt = torch.optim.AdamW(wm.parameters(), lr=1e-3, weight_decay=1e-4)
        X, Y = torch.tensor(x, device="cpu"), torch.tensor(target, device="cpu")
        for _ in range(2):
            wm.train()
            perm = torch.randperm(len(X), device="cpu")
            for i in range(0, len(X), 512):
                b = perm[i:i + 512]
                s, pred = wm(X[b])
                loss = jepa_anything_objective(pred, wm.opf.decompose(Y[b]), wm.opf.analysis_basis(), s).total
                if objective == "nce":
                    z = F.normalize(wm.opf.compose(pred), dim=-1)
                    logits = z @ F.normalize(Y[b], dim=-1).T / 0.07
                    loss = loss + 1.0 * F.cross_entropy(logits, torch.arange(len(b), device="cpu"))
                opt.zero_grad()
                loss.backward()
                opt.step()
        return wm.cpu()


@unittest.skipUnless(HAVE_DEPS, "requires numpy, torch and jepa_anything_core")
class ArchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(1)
        device = mock.patch.object(M, "DEV", "cpu")
        device.start()
        cls.addClassCleanup(device.stop)

    def setUp(self):
        rng = np.random.default_rng(42)
        self.x = rng.standard_normal((64, 20)).astype(np.float32)
        self.target = rng.standard_normal((64, 384)).astype(np.float32)

    def assert_same_model(self, expected, actual):
        e, a = expected.state_dict(), actual.state_dict()
        self.assertEqual(list(e), list(a))
        for key in e:
            self.assertEqual(e[key].shape, a[key].shape, key)
            self.assertTrue(torch.equal(e[key], a[key]), key)
        np.testing.assert_array_equal(expected.predict(self.x), actual.predict(self.x))

    def test_base_matches_legacy_constructor_exactly(self):
        torch.manual_seed(9)
        expected = LegacyWorldModel(20)
        for config in (None, "base", A.ArchConfig(), A.ArchConfig().to_dict()):
            with self.subTest(config=config):
                torch.manual_seed(9)
                self.assert_same_model(expected, M.WorldModel(20, arch=config))

    def test_presets_forward_shapes(self):
        for name, cfg in A.PRESETS.items():
            with self.subTest(preset=name):
                torch.manual_seed(3)
                wm = M.WorldModel(20, arch=cfg).eval()
                s, p = wm(torch.from_numpy(self.x[:4]))
                self.assertEqual(s.shape, (4, 384))
                self.assertEqual(p.shape, (4, 8, 48))
                self.assertEqual(wm.opf.compose(p).shape, (4, 384))
                self.assertTrue(torch.isfinite(p).all().item())

    def test_residual_identity_and_projected_width(self):
        x = torch.randn(3, 12)
        block = A.ResidualBlock(12, 12, norm="layernorm")
        with torch.no_grad():
            for p in block.hidden.parameters():
                p.zero_()
        self.assertTrue(torch.equal(block(x), x))
        self.assertEqual(A.ResidualBlock(12, 16)(x).shape, (3, 16))
        wm = M.WorldModel(20, arch={"depth": 3, "width": 32, "head_hidden_width": 16,
                                    "residual": True, "norm": "layernorm", "dropout": 0.1})
        self.assertIsInstance(wm.encoder[0], A.ResidualBlock)
        self.assertIsInstance(wm.encoder[1].skip, nn.Identity)
        self.assertTrue(any(isinstance(m, nn.LayerNorm) for m in wm.modules()))
        self.assertTrue(any(isinstance(m, nn.Dropout) for m in wm.modules()))

    def test_validation_and_json_round_trip(self):
        for cfg in (*A.PRESETS.values(), A.ArchConfig(depth=3, width=64, dropout=0.2, norm="layernorm")):
            self.assertEqual(A.ArchConfig.from_dict(cfg.to_dict()), cfg)
            self.assertEqual(A.ArchConfig.from_json(cfg.to_json()), cfg)
        for field, value in (("depth", 1), ("depth", True), ("width", 0), ("head_hidden_width", -1),
                             ("residual", 1), ("norm", "batchnorm"), ("dropout", 1.0),
                             ("dropout", float("nan")), ("name", "")):
            with self.subTest(field=field, value=value):
                with self.assertRaisesRegex(ValueError, field):
                    A.ArchConfig.from_dict({field: value})
        with self.assertRaisesRegex(ValueError, "unknown arch config fields"):
            A.ArchConfig.from_dict({"wrong": 1})
        with self.assertRaisesRegex(ValueError, "unknown arch preset"):
            M.WorldModel(20, arch="unknown")
        with self.assertRaisesRegex(ValueError, "invalid arch JSON"):
            A.ArchConfig.from_json("{")
        with self.assertRaisesRegex(ValueError, "nce_arch requires arch"):
            M.train(self.x, self.target, objective="nce_arch", epochs=0)
        with self.assertRaisesRegex(ValueError, "only supported"):
            M.train(self.x, self.target, objective="mse", arch="deep", epochs=0)

    def test_grid_unique_stable_names_and_cli(self):
        grid = list(A.sweep_grid([2, 3, 2], [32, 64], [False, True]))
        self.assertEqual(len(grid), 8)
        self.assertEqual([c.name for c in grid],
                         [f"d{d}-w{w}-r{r}" for d in (2, 3) for w in (32, 64) for r in (0, 1)])
        self.assertEqual(len({c.name for c in grid}), len(grid))
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["arch", "--list"]), contextlib.redirect_stdout(out):
            A.main()
        listed = json.loads(out.getvalue())
        self.assertEqual(set(listed["presets"]), set(A.PRESETS))
        self.assertEqual(len(listed["grid"]), 8)
        for cfg in listed["grid"]:
            A.ArchConfig.from_dict(cfg)

    def test_nce_known_answer(self):
        pred = 2 * torch.eye(2)
        target = 3 * torch.eye(2)
        actual = A.nce_loss(pred, target, temperature=1.0)
        self.assertAlmostEqual(actual.item(), math.log1p(math.exp(-1)), places=6)

    def test_nce_gradients_reach_predictor(self):
        torch.manual_seed(4)
        wm = M.WorldModel(20, arch={"width": 32, "head_hidden_width": 16, "depth": 3,
                                    "residual": True, "norm": "layernorm"})
        _, p = wm(torch.from_numpy(self.x[:8]))
        loss = A.nce_loss(wm.opf.compose(p), torch.from_numpy(self.target[:8]))
        loss.backward()
        for group in (wm.encoder, *wm.heads, wm.opf):
            gradients = [p.grad for p in group.parameters() if p.requires_grad]
            self.assertTrue(gradients)
            self.assertTrue(all(g is not None and torch.isfinite(g).all().item() for g in gradients))
            self.assertTrue(any(torch.count_nonzero(g).item() > 0 for g in gradients))

    def test_train_new_objective_predicts_raw_space(self):
        cfg = A.ArchConfig(depth=3, width=48, head_hidden_width=32, residual=True,
                           norm="layernorm", dropout=0.1)
        wm = M.train(self.x, self.target, objective="nce_arch", arch=cfg, epochs=2, seed=5)
        self.assertIsInstance(wm, M.WorldModel)
        self.assertIsInstance(wm.encoder[0], A.ResidualBlock)
        pred = wm.predict(self.x)
        self.assertEqual(pred.shape, (64, 384))
        self.assertEqual(pred.dtype, np.float32)
        self.assertTrue(np.isfinite(pred).all())

    def test_legacy_train_paths_and_base_nce_equivalence(self):
        for objective in ("nce", "mse"):
            with self.subTest(objective=objective):
                expected = legacy_train(self.x, self.target, objective, seed=7)
                with mock.patch.object(A, "build_predictor", side_effect=AssertionError("new architecture path")), \
                     mock.patch.object(A, "nce_loss", side_effect=AssertionError("new loss path")):
                    kwargs = {} if objective == "nce" else {"objective": "mse"}
                    first = M.train(self.x, self.target, epochs=2, seed=7, **kwargs)
                    second = M.train(self.x, self.target, epochs=2, seed=7, objective=objective)
                self.assert_same_model(expected, first)
                self.assert_same_model(first, second)
                if objective == "nce":
                    base = M.train(self.x, self.target, objective="nce_arch", arch="base", epochs=2, seed=7)
                    self.assert_same_model(first, base)


if __name__ == "__main__":
    unittest.main()
