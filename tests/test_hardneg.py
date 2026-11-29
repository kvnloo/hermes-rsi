"""Offline tests for the hardneg and cosine JEPA variants."""
import math
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))

try:
    import numpy as np
    import torch
    from torch.nn import functional as F
    from jepa_anything_core import OrthogonalFactorProjection, jepa_anything_objective
except ImportError:
    HAVE_DEPS = False
else:
    HAVE_DEPS = True
    from rsi_sidecar import hardneg as H
    from rsi_sidecar import model as M


@unittest.skipUnless(HAVE_DEPS, "requires numpy, torch and jepa_anything_core")
class HardnegTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        threads = torch.get_num_threads()
        cls.addClassCleanup(torch.set_num_threads, threads)
        torch.set_num_threads(1)
        device = patch.object(M, "DEV", "cpu")
        device.start()
        cls.addClassCleanup(device.stop)

    def test_beta_zero_recovers_existing_nce(self):
        rng = torch.Generator().manual_seed(5)
        z = torch.randn(8, 20, generator=rng)
        y = torch.randn(8, 20, generator=rng)
        logits = F.normalize(z, dim=-1) @ F.normalize(y, dim=-1).T / 0.07
        expected = F.cross_entropy(logits, torch.arange(len(z)))
        nce, margin = H.hardneg_terms(z, y, beta=0, temperature=0.07)
        self.assertAlmostEqual((nce + 0.0 * margin).item(), expected.item(), delta=1e-6)

    def test_hard_negative_weights_and_known_loss(self):
        z = torch.tensor([[1., 0.], [0., 1.], [-1., 0.]])
        similarities = z @ z.T
        uniform = H._negative_log_weights(similarities, 0.0).exp()
        harder = H._negative_log_weights(similarities, 2.0).exp()
        torch.testing.assert_close(uniform, torch.ones_like(uniform) - torch.eye(3))
        torch.testing.assert_close(harder.diagonal(), torch.zeros(3))
        torch.testing.assert_close(harder.sum(dim=1), torch.full((3,), 2.0))
        self.assertGreater(harder[0, 1].item(), uniform[0, 1].item())
        self.assertLess(harder[0, 2].item(), uniform[0, 2].item())

        # At temperature 1 the positive contribution is e. The two outer
        # rows have negatives 0 and -1; the middle row has two zeros.
        w0 = 2.0 / (1.0 + math.exp(-2.0))
        w1 = 2.0 - w0
        outer = math.log1p((w0 + w1 * math.exp(-1.0)) / math.e)
        middle = math.log1p(2.0 / math.e)
        nce, margin = H.hardneg_terms(z, z, beta=2.0, temperature=1.0)
        self.assertAlmostEqual(nce.item(), (2 * outer + middle) / 3, delta=1e-6)
        self.assertEqual(margin.item(), 0.0)

    def test_triplet_margin_active_and_inactive(self):
        y = torch.eye(2)
        _, good = H.hardneg_terms(y, y, margin=0.1)
        _, bad = H.hardneg_terms(y.flip(0), y, margin=0.1)
        self.assertEqual(good.item(), 0.0)
        self.assertAlmostEqual(bad.item(), 1.1, delta=1e-6)

    def test_singleton_and_empty_batches(self):
        for n in (0, 1):
            with self.subTest(n=n):
                z = torch.ones(n, 4, requires_grad=True)
                nce, margin = H.hardneg_terms(z, torch.ones_like(z))
                self.assertEqual(nce.item(), 0.0)
                self.assertEqual(margin.item(), 0.0)
                (nce + margin).backward()
                torch.testing.assert_close(z.grad, torch.zeros_like(z))

    def test_cosine_known_directions(self):
        z = torch.tensor([[1., 0.], [0., 2.]])
        self.assertAlmostEqual(H.cosine_loss(z, 3 * z).item(), 0.0, delta=1e-6)
        self.assertAlmostEqual(H.cosine_loss(z, -3 * z).item(), 2.0, delta=1e-6)

    def test_auxiliary_gradients_reach_world_model(self):
        for objective in ("hardneg", "cosine"):
            with self.subTest(objective=objective):
                torch.manual_seed(11)
                wm = M.WorldModel(20)
                x = torch.randn(8, 20)
                y = torch.randn(8, M.D)
                _, pred = wm(x)
                composed = wm.opf.compose(pred)
                if objective == "hardneg":
                    nce, margin = H.hardneg_terms(composed, y)
                    loss = nce + 0.5 * margin
                else:
                    loss = H.cosine_loss(composed, y)
                self.assertTrue(torch.isfinite(loss).item())
                loss.backward()
                for group in (wm.encoder, *wm.heads, wm.opf):
                    grads = [p.grad for p in group.parameters()
                             if p.requires_grad and p.grad is not None]
                    self.assertTrue(grads)
                    self.assertTrue(all(torch.isfinite(g).all().item() for g in grads))
                    self.assertTrue(any(torch.count_nonzero(g).item() for g in grads))

    @staticmethod
    def data():
        rng = np.random.default_rng(4)
        x = rng.standard_normal((64, 20)).astype(np.float32)
        y = rng.standard_normal((64, M.D)).astype(np.float32)
        y /= np.linalg.norm(y, axis=1, keepdims=True)
        return x, y

    def test_train_new_objectives(self):
        x, y = self.data()
        for objective in ("hardneg", "cosine"):
            with self.subTest(objective=objective):
                wm = M.train(x, y, objective=objective, epochs=2, seed=3)
                self.assertIsInstance(wm, M.WorldModel)
                pred = wm.predict(x)
                self.assertEqual(pred.shape, (len(x), 384))
                self.assertEqual(pred.dtype, np.float32)
                self.assertTrue(np.isfinite(pred).all())

    def assert_same_model(self, first, second, x):
        for key, value in first.state_dict().items():
            torch.testing.assert_close(value, second.state_dict()[key], rtol=0, atol=0)
        np.testing.assert_array_equal(first.predict(x), second.predict(x))

    def test_legacy_objectives_repeat_and_do_not_enter_new_paths(self):
        x, y = self.data()
        with patch.object(H, "hardneg_terms", side_effect=AssertionError("hardneg entered")) as hn, \
             patch.object(H, "cosine_loss", side_effect=AssertionError("cosine entered")) as co:
            default = M.train(x, y, epochs=2, seed=7)
            explicit_nce = M.train(x, y, objective="nce", epochs=2, seed=7)
            self.assert_same_model(default, explicit_nce, x)
            mse1 = M.train(x, y, objective="mse", epochs=2, seed=7)
            mse2 = M.train(x, y, objective="mse", epochs=2, seed=7)
            self.assert_same_model(mse1, mse2, x)
            hn.assert_not_called()
            co.assert_not_called()


if __name__ == "__main__":
    unittest.main()
