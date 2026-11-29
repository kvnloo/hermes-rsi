"""CPU-only, offline regression tests for the EMA training objective."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))

try:
    import numpy as np
    import torch
    from torch.nn import functional as F
    from jepa_anything_core import OrthogonalFactorProjection, jepa_anything_objective
except ImportError:
    HAS_DEPS = False
else:
    HAS_DEPS = True
    from rsi_sidecar import ema_target, model as M


@unittest.skipUnless(HAS_DEPS, "numpy, torch and jepa_anything_core are required")
class EMATargetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        threads = torch.get_num_threads()
        torch.set_num_threads(1)
        cls.addClassCleanup(torch.set_num_threads, threads)
        device = mock.patch.object(M, "DEV", "cpu")
        device.start()
        cls.addClassCleanup(device.stop)

    def setUp(self):
        torch.manual_seed(13)
        rng = np.random.default_rng(13)
        self.x = rng.normal(size=(64, 20)).astype(np.float32)
        y = rng.normal(size=(64, M.D)).astype(np.float32)
        self.y = y / np.linalg.norm(y, axis=1, keepdims=True)

    def test_known_smooth_l1(self):
        helper = ema_target.EMATarget(2, 2)
        with torch.no_grad():
            for layer in (*helper.h, helper.g_ema):
                layer.weight.copy_(torch.eye(2))
                layer.bias.zero_()
        pred = torch.tensor([[0., 2.], [3., 0.]])
        target = torch.tensor([[1., 0.], [1., 0.]])
        # Errors [-1, 2, 2, 0]; mean of [0.5, 1.5, 1.5, 0].
        self.assertEqual(helper(pred, target).item(), 0.875)

    def test_gradients_and_exact_post_step_ema(self):
        helper = ema_target.EMATarget(4, 3, momentum=0.75)
        pred = torch.randn(8, 4, requires_grad=True)
        target = torch.randn(8, 4, requires_grad=True)
        old = [p.detach().clone() for p in helper.g_ema.parameters()]
        for online, moving in zip(helper.g.parameters(), helper.g_ema.parameters()):
            torch.testing.assert_close(online, moving, rtol=0, atol=0)
            self.assertFalse(moving.requires_grad)
        opt = torch.optim.SGD(helper.h.parameters(), lr=0.1)
        loss = helper(pred, target)
        self.assertTrue(torch.isfinite(loss).item())
        loss.backward()
        for param in [pred, *helper.h.parameters()]:
            self.assertIsNotNone(param.grad)
            self.assertTrue(torch.isfinite(param.grad).all().item())
            self.assertGreater(param.grad.abs().sum().item(), 0)
        self.assertIsNone(target.grad)
        for param in helper.g_ema.parameters():
            self.assertIsNone(param.grad)
        opt.step()
        for before, moving in zip(old, helper.g_ema.parameters()):
            torch.testing.assert_close(before, moving, rtol=0, atol=0)
        self.assertTrue(any(not torch.equal(before, online)
                            for before, online in zip(old, helper.g.parameters())))
        helper.update_target()
        for before, online, moving in zip(old, helper.g.parameters(), helper.g_ema.parameters()):
            expected = 0.75 * before + 0.25 * online.detach()
            torch.testing.assert_close(moving, expected, rtol=0, atol=0)
            self.assertFalse(moving.requires_grad)
            self.assertIsNone(moving.grad)

    def test_constant_target_collapse(self):
        helper = ema_target.EMATarget(4, 3)
        with self.assertLogs(ema_target.__name__, level="INFO") as logs:
            std, collapsed = helper.report_collapse(torch.ones(64, 4))
        self.assertTrue(collapsed)
        self.assertEqual(std.shape, (3,))
        torch.testing.assert_close(std, torch.zeros(3), rtol=0, atol=1e-7)
        self.assertTrue(any("per-dimension" in line for line in logs.output))
        self.assertTrue(any("WARNING" in line and "collapse" in line for line in logs.output))
        std, collapsed = helper.collapse_stats(torch.randn(64, 4))
        self.assertFalse(collapsed)
        self.assertTrue((std > helper.collapse_threshold).all().item())

    def test_train_raw_prediction_and_checkpoint_compatibility(self):
        with self.assertLogs(ema_target.__name__, level="INFO") as logs:
            wm = M.train(self.x, self.y, objective="ema", epochs=2, seed=9)
        self.assertIsInstance(wm, M.WorldModel)
        pred = wm.predict(self.x)
        self.assertEqual(pred.shape, (64, 384))
        self.assertEqual(pred.dtype, np.dtype(np.float32))
        self.assertTrue(np.isfinite(pred).all())
        self.assertTrue(any("per-dimension" in line for line in logs.output))
        plain = M.WorldModel(20)
        self.assertEqual(set(wm.state_dict()), set(plain.state_dict()))
        plain.load_state_dict(wm.state_dict(), strict=True)
        np.testing.assert_array_equal(plain.predict(self.x), pred)

    def _original_train(self, objective, seed):
        """Frozen pre-EMA train loop from main, to detect baseline RNG drift."""
        torch.manual_seed(seed)
        wm = M.WorldModel(self.x.shape[1]).to(M.DEV)
        opt = torch.optim.AdamW(wm.parameters(), lr=1e-3, weight_decay=1e-4)
        X, Y = torch.tensor(self.x, device=M.DEV), torch.tensor(self.y, device=M.DEV)
        for _ in range(2):
            wm.train()
            perm = torch.randperm(len(X), device=M.DEV)
            for i in range(0, len(X), 512):
                b = perm[i:i + 512]
                s, pred = wm(X[b])
                loss = jepa_anything_objective(pred, wm.opf.decompose(Y[b]), wm.opf.analysis_basis(), s).total
                if objective == "nce":
                    z = F.normalize(wm.opf.compose(pred), dim=-1)
                    logits = z @ F.normalize(Y[b], dim=-1).T / 0.07
                    loss = loss + 1.0 * F.cross_entropy(logits, torch.arange(len(b), device=M.DEV))
                opt.zero_grad()
                loss.backward()
                opt.step()
        return wm.cpu()

    def _assert_same_model(self, actual, expected):
        self.assertEqual(set(actual.state_dict()), set(expected.state_dict()))
        for name, value in actual.state_dict().items():
            torch.testing.assert_close(value, expected.state_dict()[name], rtol=0, atol=0)
        np.testing.assert_array_equal(actual.predict(self.x), expected.predict(self.x))

    def test_legacy_objectives_are_exact_and_never_create_ema(self):
        with mock.patch.object(ema_target, "EMATarget", side_effect=AssertionError("EMA entered")) as ctor:
            default = M.train(self.x, self.y, epochs=2, seed=7)
            nce = M.train(self.x, self.y, objective="nce", epochs=2, seed=7)
            mse = M.train(self.x, self.y, objective="mse", epochs=2, seed=7)
            mse_repeat = M.train(self.x, self.y, objective="mse", epochs=2, seed=7)
            ctor.assert_not_called()
        self._assert_same_model(default, nce)
        self._assert_same_model(nce, self._original_train("nce", 7))
        self._assert_same_model(mse, mse_repeat)
        self._assert_same_model(mse, self._original_train("mse", 7))


if __name__ == "__main__":
    unittest.main()
