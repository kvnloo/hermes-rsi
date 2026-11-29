"""Offline tests for the standardized-slice V2 SIGReg arm."""
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))

try:
    import numpy as np
    import torch
    from jepa_anything_core import OrthogonalFactorProjection, jepa_anything_objective
except (ImportError, OSError):
    HAS_DEPS = False
else:
    HAS_DEPS = True
    from rsi_sidecar import model as M
    from rsi_sidecar import sigreg as S


@unittest.skipUnless(HAS_DEPS, "requires numpy, torch and jepa_anything_core")
class SigregTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Keep the QR and pseudoinverse in the real WorldModel CPU-sized and
        # avoid thread oversubscription for these small test batches.
        threads = torch.get_num_threads()
        cls.addClassCleanup(torch.set_num_threads, threads)
        torch.set_num_threads(1)
        patch = mock.patch.object(M, "DEV", "cpu")
        patch.start()
        cls.addClassCleanup(patch.stop)

    def loss(self, z, *, seed=11, slices=32, knots=17):
        return S.sigreg_loss(z, generator=S.make_generator(z.device, seed),
                             num_slices=slices, knots=knots)

    def data(self, n=64):
        rng = np.random.default_rng(23)
        x = rng.standard_normal((n, 20)).astype(np.float32)
        target = rng.standard_normal((n, M.D)).astype(np.float32)
        target /= np.linalg.norm(target, axis=1, keepdims=True)
        return x, target

    def test_known_ecf_and_trapezoid(self):
        # Population-standardized samples are [-1, -1, 1, 1] (up to sign).
        # Their CF is cos(t); the constant sample has CF 1.
        for values, cf in (([1., 1., 3., 3.], math.cos),
                           ([2., 2., 2., 2.], lambda t: 1.0)):
            z = torch.tensor(values, dtype=torch.float64).reshape(-1, 1)
            for knots in (9, 17):
                with self.subTest(values=values, knots=knots):
                    dt = 10.0 / (knots - 1)
                    expected = 0.0
                    for j in range(knots):
                        t = -5 + dt * j
                        phi = math.exp(-t * t / 2)
                        endpoint = 0.5 if j in (0, knots - 1) else 1.0
                        expected += endpoint * (cf(t) - phi) ** 2 * phi
                    expected *= len(values) * dt
                    self.assertAlmostEqual(self.loss(z, knots=knots).item(), expected, places=10)

    def test_gaussian_vs_nongaussian(self):
        # Use low dimensional slices so CLT mixing does not obscure marginal
        # deviations, and N large enough to separate them from sampling noise.
        g = torch.Generator().manual_seed(91)
        n = 4096
        normal = torch.randn((n, 2), generator=g)
        heavy = normal.pow(3)
        uniform = torch.rand((n, 2), generator=g) * 2 - 1
        gaussian = self.loss(normal).item()
        # N-scaled Epps-Pulley has a nonzero finite-sample null statistic.
        self.assertLess(gaussian, 2.0)
        self.assertLess(gaussian / n, 0.001)
        for name, sample in (("constant", torch.ones_like(normal)),
                             ("heavy", heavy), ("uniform", uniform)):
            with self.subTest(distribution=name):
                self.assertGreater(self.loss(sample).item(), gaussian + 1.0)

    def test_standardization_and_seed_isolation(self):
        z = torch.randn((64, 8), generator=torch.Generator().manual_seed(3))
        state = torch.random.get_rng_state().clone()
        first = self.loss(z)
        self.assertTrue(torch.equal(first, self.loss(z)))
        self.assertTrue(torch.allclose(first, self.loss(z * 3 + 7), atol=1e-5, rtol=1e-5))
        g = S.make_generator(z.device, 11)
        a = S.sigreg_loss(z, generator=g, num_slices=32)
        b = S.sigreg_loss(z, generator=g, num_slices=32)
        self.assertTrue(torch.equal(first, a))
        self.assertFalse(torch.equal(a, b))
        self.assertTrue(torch.equal(state, torch.random.get_rng_state()))

    def test_finite_gradients_and_small_batch_guard(self):
        for sample in (torch.randn((64, 8), generator=torch.Generator().manual_seed(7)),
                       torch.ones(64, 8), torch.ones(3, 8)):
            z = sample.requires_grad_()
            g = S.make_generator(z.device, 11)
            state = g.get_state().clone()
            loss = S.sigreg_loss(z, generator=g, num_slices=8)
            loss.backward()
            self.assertTrue(torch.isfinite(loss))
            self.assertTrue(torch.isfinite(z.grad).all())
            if len(z) < 4:
                self.assertEqual(loss.item(), 0.0)
                self.assertTrue(torch.equal(state, g.get_state()))
            elif sample.std() > 0:
                self.assertGreater(z.grad.abs().sum().item(), 0.0)

    def test_gradients_reach_world_model(self):
        x, _ = self.data()
        torch.manual_seed(5)
        wm = M.WorldModel(x.shape[1])
        _, pred = wm(torch.from_numpy(x))
        z = wm.opf.compose(pred)
        self.loss(z, slices=8).backward()
        for group in (wm.encoder, *wm.heads, wm.opf):
            grads = [p.grad for p in group.parameters() if p.requires_grad]
            self.assertTrue(grads)
            self.assertTrue(all(g is not None and torch.isfinite(g).all() for g in grads))
            self.assertTrue(any(g.abs().sum().item() > 0 for g in grads))

    def test_train_sigreg_predicts_raw_shape(self):
        x, y = self.data()
        wm = M.train(x, y, objective="sigreg", epochs=2, seed=17,
                     sigreg_num_slices=8, sigreg_knots=9)
        self.assertIsInstance(wm, M.WorldModel)
        pred = wm.predict(x)
        self.assertEqual(pred.shape, (len(x), 384))
        self.assertEqual(pred.dtype, np.float32)
        self.assertTrue(np.isfinite(pred).all())
        with torch.no_grad():
            raw = wm.opf.compose(wm(torch.from_numpy(x))[1]).numpy()
        np.testing.assert_array_equal(pred, raw)

    def baseline_train(self, x, target, objective, seed=17):
        # Snapshot of the pre-V2 train loop (main 1fb9c0c), on CPU.
        # Comparing to this, rather than just comparing two new runs,
        # detects accidental RNG draws and changes to legacy optimization.
        torch.manual_seed(seed)
        wm = M.WorldModel(x.shape[1]).to(M.DEV)
        opt = torch.optim.AdamW(wm.parameters(), lr=1e-3, weight_decay=1e-4)
        X, Y = torch.tensor(x, device=M.DEV), torch.tensor(target, device=M.DEV)
        for _ in range(2):
            wm.train()
            perm = torch.randperm(len(X), device=M.DEV)
            for i in range(0, len(X), 512):
                b = perm[i:i + 512]
                s, pred = wm(X[b])
                loss = jepa_anything_objective(pred, wm.opf.decompose(Y[b]), wm.opf.analysis_basis(), s).total
                if objective == "nce":
                    z = M.F.normalize(wm.opf.compose(pred), dim=-1)
                    logits = z @ M.F.normalize(Y[b], dim=-1).T / 0.07
                    loss = loss + M.F.cross_entropy(logits, torch.arange(len(b), device=M.DEV))
                opt.zero_grad()
                loss.backward()
                opt.step()
        return wm.cpu()

    def assert_same_model(self, expected, actual, x):
        for name, param in expected.state_dict().items():
            self.assertTrue(torch.equal(param, actual.state_dict()[name]), name)
        np.testing.assert_array_equal(expected.predict(x), actual.predict(x))

    def test_legacy_objectives_match_pre_v2_and_rng(self):
        x, y = self.data()
        with mock.patch.object(S, "make_generator", side_effect=AssertionError("SIGReg generator used")), \
             mock.patch.object(S, "sigreg_loss", side_effect=AssertionError("SIGReg loss used")):
            for objective in ("mse", "nce"):
                with self.subTest(objective=objective):
                    old = self.baseline_train(x, y, objective)
                    state = torch.random.get_rng_state().clone()
                    kwargs = {"objective": objective, "epochs": 2, "seed": 17}
                    actual = M.train(x, y, **kwargs)
                    self.assertTrue(torch.equal(state, torch.random.get_rng_state()))
                    self.assert_same_model(old, actual, x)
                    if objective == "nce":
                        kwargs.pop("objective")  # default must remain NCE
                    repeat = M.train(x, y, **kwargs)
                    self.assertTrue(torch.equal(state, torch.random.get_rng_state()))
                    self.assert_same_model(actual, repeat, x)

    def test_train_skips_tiny_batch(self):
        x, y = self.data(3)
        mse = M.train(x, y, objective="mse", epochs=2, seed=17)
        state = torch.random.get_rng_state().clone()
        with mock.patch.object(S, "make_generator", side_effect=AssertionError("tiny sketch")), \
             mock.patch.object(S, "sigreg_loss", side_effect=AssertionError("tiny loss")):
            actual = M.train(x, y, objective="sigreg", epochs=2, seed=17)
        self.assertTrue(torch.equal(state, torch.random.get_rng_state()))
        self.assert_same_model(mse, actual, x)


if __name__ == "__main__":
    unittest.main()
