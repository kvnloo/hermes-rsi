"""Offline VICReg checks; optional sidecar dependencies are required to run."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))

try:
    import numpy as np
    import torch
    from jepa_anything_core import OrthogonalFactorProjection, jepa_anything_objective
except ImportError:
    HAVE_DEPS = False
else:
    HAVE_DEPS = True
    from rsi_sidecar import model as M
    from rsi_sidecar import vicreg


@unittest.skipUnless(HAVE_DEPS, "requires numpy, torch and jepa_anything_core")
class VicregTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        threads = torch.get_num_threads()
        cls.addClassCleanup(torch.set_num_threads, threads)
        torch.set_num_threads(1)

    def setUp(self):
        device = mock.patch.object(M, "DEV", "cpu")
        device.start()
        self.addCleanup(device.stop)

    @staticmethod
    def data():
        rng = np.random.default_rng(7)
        x = rng.standard_normal((64, 20)).astype(np.float32)
        y = rng.standard_normal((64, M.D)).astype(np.float32)
        y /= np.linalg.norm(y, axis=1, keepdims=True)
        return x, y

    def test_known_terms(self):
        diagonal = torch.tensor([[1., 1.], [1., -1.], [-1., 1.], [-1., -1.]])
        var, cov = vicreg.vicreg_terms(diagonal, gamma=1.)
        self.assertEqual(var.item(), 0.)
        self.assertEqual(cov.item(), 0.)

        collapsed = torch.zeros(4, 2)
        var, cov = vicreg.vicreg_terms(collapsed, gamma=1.)
        self.assertEqual(var.item(), 1.)
        self.assertEqual(cov.item(), 0.)

        correlated = torch.tensor([[1., 1.], [-1., -1.]])
        var, cov = vicreg.vicreg_terms(correlated, gamma=2.)
        self.assertAlmostEqual(var.item(), 2. - 2. ** 0.5, places=6)
        self.assertEqual(cov.item(), 4.)

    def test_target_gamma_is_detached_and_singleton_is_safe(self):
        z = torch.zeros(2, 2, requires_grad=True)
        target = torch.tensor([[-.1, .2], [.1, -.2]], requires_grad=True)
        gamma = target.std(0).mean().detach()
        loss = vicreg.vicreg_regularizer(z, target)
        torch.testing.assert_close(loss, gamma)
        loss.backward()
        self.assertIsNone(target.grad)
        self.assertTrue(torch.isfinite(z.grad).all().item())

        singleton = torch.ones(1, 2, requires_grad=True)
        loss = vicreg.vicreg_regularizer(singleton, target[:1])
        self.assertEqual(loss.item(), 0.)
        loss.backward()
        self.assertTrue(torch.equal(singleton.grad, torch.zeros_like(singleton)))

    def test_gradients_reach_world_model(self):
        torch.manual_seed(11)
        x, y = self.data()
        wm = M.WorldModel(x.shape[1])
        _, pred = wm(torch.from_numpy(x))
        z = wm.opf.compose(pred)
        loss = vicreg.vicreg_regularizer(z, torch.from_numpy(y), gamma=1.)
        loss.backward()

        for name, module in (("encoder", wm.encoder), ("heads", wm.heads), ("opf", wm.opf)):
            with self.subTest(module=name):
                grads = [p.grad for p in module.parameters() if p.requires_grad]
                self.assertTrue(grads)
                self.assertTrue(all(g is not None and torch.isfinite(g).all().item() for g in grads))
                self.assertTrue(any(torch.count_nonzero(g).item() > 0 for g in grads))

    def test_train_predict(self):
        x, y = self.data()
        with mock.patch.object(vicreg, "vicreg_regularizer", wraps=vicreg.vicreg_regularizer) as regularizer:
            wm = M.train(x, y, objective="vicreg", epochs=2, seed=13)
        self.assertEqual(regularizer.call_count, 2)
        self.assertIsInstance(wm, M.WorldModel)
        pred = wm.predict(x)
        self.assertEqual(pred.shape, (len(x), 384))
        self.assertEqual(pred.dtype, np.float32)
        self.assertTrue(np.isfinite(pred).all())

    def assert_same_models(self, first, second, x):
        np.testing.assert_array_equal(first.predict(x), second.predict(x))
        a, b = first.state_dict(), second.state_dict()
        self.assertEqual(a.keys(), b.keys())
        for name in a:
            self.assertTrue(torch.equal(a[name], b[name]), name)

    def test_legacy_objectives_do_not_enter_vicreg(self):
        x, y = self.data()
        with mock.patch.object(vicreg, "vicreg_regularizer",
                               side_effect=AssertionError("legacy objective entered VICReg")) as regularizer:
            default = M.train(x, y, epochs=2, seed=17)
            nce = M.train(x, y, objective="nce", epochs=2, seed=17)
            self.assert_same_models(default, nce, x)
            mse1 = M.train(x, y, objective="mse", epochs=2, seed=17)
            mse2 = M.train(x, y, objective="mse", epochs=2, seed=17)
            self.assert_same_models(mse1, mse2, x)
        regularizer.assert_not_called()


if __name__ == "__main__":
    unittest.main()
