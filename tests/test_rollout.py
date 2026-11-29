"""Offline rollout regression tests; no encoder/model downloads."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sidecar"))

try:
    import numpy as np
    import torch
    import jepa_anything_core
except ImportError:
    HAVE_DEPS = False
else:
    HAVE_DEPS = True
    from rsi_sidecar import model as M
    from rsi_sidecar import rollout as R
    from rsi_sidecar.sources import Turn


@unittest.skipUnless(HAVE_DEPS, "requires numpy, torch and jepa_anything_core")
class RolloutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Keep these tiny tests fast and reproducible even on GPU hosts.
        old_threads = torch.get_num_threads()
        cls.addClassCleanup(torch.set_num_threads, old_threads)
        torch.set_num_threads(1)
        patch = mock.patch.object(M, "DEV", "cpu")
        patch.start()
        cls.addClassCleanup(patch.stop)

    def feature_fixture(self):
        sids = ["a", "b", "a", "a", "b", "a", "a"]
        turns = [Turn(sid, "agent", "", f"ask{i}", f"reply{i}",
                      ["read"] if i % 2 else ["write"], f"next{i}")
                 for i, sid in enumerate(sids)]
        a = np.arange(14, dtype=np.float32).reshape(7, 2) + 1
        emb = {"ask": a, "reply": a + 100, "next": a + 200,
               "p_ask": np.arange(7, dtype=np.float32) / 10}
        return turns, emb

    def test_feature_layout_padding_and_flags(self):
        turns, emb = self.feature_fixture()
        x = R.rollout_features(turns, emb)
        base = np.hstack([emb["ask"], emb["reply"],
                          M.tool_counts(turns, M.tool_vocab(turns))])
        self.assertEqual(x.dtype, np.float32)
        self.assertEqual(x.shape, (7, base.shape[1] + 3 * 7 + 3))
        np.testing.assert_array_equal(x[:, :base.shape[1]], base)
        np.testing.assert_array_equal(x[:, -3:], M.history_features(turns, emb["p_ask"]))
        slots = x[:, base.shape[1]:-3].reshape(7, 3, 7)
        np.testing.assert_array_equal(slots[[0, 1]], np.zeros((2, 3, 7), np.float32))
        np.testing.assert_array_equal(slots[2, :, -1], [1, 0, 0])
        np.testing.assert_array_equal(slots[2, 1:], np.zeros((2, 7), np.float32))

        def slot(i):
            return np.concatenate([emb[key][i] for key in ("ask", "reply", "next")]
                                  + [np.ones(1, np.float32)])

        np.testing.assert_array_equal(slots[2, 0], slot(0))
        np.testing.assert_array_equal(slots[4, 0], slot(1))
        np.testing.assert_array_equal(slots[4, 1:], np.zeros((2, 7), np.float32))
        np.testing.assert_array_equal(slots[6], np.stack([slot(i) for i in (5, 3, 2)]))
        bare = {key: value for key, value in emb.items() if key != "p_ask"}
        np.testing.assert_array_equal(R.rollout_features(turns, bare, k=1)[:, -3:],
                                      M.history_features(turns, np.zeros(7, np.float32)))

    def test_no_current_future_or_cross_session_next_leakage(self):
        turns, emb = self.feature_fixture()
        before = R.rollout_features(turns, emb)
        changed = {key: value.copy() for key, value in emb.items()}
        changed["next"][[2, 3, 5, 6]] += 1000
        after = R.rollout_features(turns, changed)
        # Turn 2 cannot see its own or any later next. Session b cannot see a.
        np.testing.assert_array_equal(before[[0, 1, 2, 4]], after[[0, 1, 2, 4]])
        self.assertFalse(np.array_equal(before[3], after[3]))

    def test_masking_changes_only_whole_slots(self):
        torch.manual_seed(23)
        base = torch.randn(64, 5)
        slots = torch.ones(64, 3, 4)
        hist = torch.randn(64, 3)
        x = torch.cat([base, slots.reshape(64, 12), hist], dim=1)
        original = x.clone()
        out = R.mask_slots(x, k=3, slot_dim=4, mask_prob=0.5)
        torch.testing.assert_close(out[:, :5], base, rtol=0, atol=0)
        torch.testing.assert_close(out[:, -3:], hist, rtol=0, atol=0)
        torch.testing.assert_close(x, original, rtol=0, atol=0)
        result = out[:, 5:-3].reshape(64, 3, 4)
        masked = (result == 0).all(-1)
        intact = (result == slots).all(-1)
        self.assertTrue(bool((masked | intact).all()))
        self.assertTrue(bool(masked.any() and intact.any()))
        torch.testing.assert_close(R.mask_slots(x, k=3, slot_dim=4, mask_prob=0),
                                   x, rtol=0, atol=0)
        all_masked = R.mask_slots(x, k=3, slot_dim=4, mask_prob=1)
        self.assertEqual(torch.count_nonzero(all_masked[:, 5:-3]).item(), 0)

    def test_masked_loss_known_answer(self):
        class Toy(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.opf = SimpleNamespace(compose=lambda pred: pred)

            def forward(self, x):
                return x, x[:, :1] + x[:, 1:2]

        x = torch.tensor([[2., 9., 9., 9., 1., 4., 5., 6.],
                          [4., 9., 9., 9., 1., 4., 5., 6.]])
        loss = R.masked_rollout_loss(Toy(), x, torch.zeros(2, 1),
                                     k=1, slot_dim=4, mask_prob=1)
        self.assertEqual(loss.item(), 10.0)  # (2**2 + 4**2) / 2

    def test_masked_loss_gradients(self):
        torch.manual_seed(12)
        wm = M.WorldModel(20)
        x = torch.randn(8, 20)
        target = torch.randn(8, M.D)
        loss = R.masked_rollout_loss(wm, x, target, k=3, slot_dim=4, mask_prob=0.5)
        self.assertTrue(bool(torch.isfinite(loss)))
        loss.backward()
        for module in [wm.encoder, *wm.heads]:
            grads = [p.grad for p in module.parameters() if p.requires_grad]
            self.assertTrue(all(g is not None and bool(torch.isfinite(g).all()) for g in grads))
            self.assertTrue(any(bool(g.abs().sum() > 0) for g in grads))
        for p in wm.opf.parameters():
            if p.grad is not None:
                self.assertTrue(bool(torch.isfinite(p.grad).all()))

    def training_fixture(self):
        rng = np.random.default_rng(7)
        x = rng.standard_normal((64, 20)).astype(np.float32)
        x[:, [8, 12, 16]] = 1.0  # three present flags
        target = rng.standard_normal((64, M.D)).astype(np.float32)
        return x, target

    def test_train_and_unmasked_deterministic_predict(self):
        x, target = self.training_fixture()
        with mock.patch.object(R, "mask_slots", wraps=R.mask_slots) as masking:
            wm = M.train(x, target, objective="rollout", rollout_k=3,
                         rollout_slot_dim=4, epochs=2, seed=17)
            self.assertEqual(masking.call_count, 2)
        self.assertIsInstance(wm, M.WorldModel)
        with mock.patch.object(R, "mask_slots", side_effect=AssertionError("eval must not mask")):
            wm.train()
            prediction = wm.predict(x)
            np.testing.assert_array_equal(prediction, wm.predict(x))
        self.assertFalse(wm.training)
        self.assertEqual(prediction.shape, (64, M.D))
        self.assertEqual(prediction.dtype, np.float32)
        self.assertTrue(np.isfinite(prediction).all())

    def test_legacy_objectives_repeatable_and_bypass_rollout(self):
        x, target = self.training_fixture()
        with mock.patch.object(R, "masked_rollout_loss",
                               side_effect=AssertionError("legacy objective entered rollout")):
            for first, second in [({}, {"objective": "nce"}),
                                  ({"objective": "mse"}, {"objective": "mse"})]:
                a = M.train(x, target, epochs=2, seed=11, **first)
                b = M.train(x, target, epochs=2, seed=11, **second)
                np.testing.assert_array_equal(a.predict(x), b.predict(x))
                for name, value in a.state_dict().items():
                    torch.testing.assert_close(value, b.state_dict()[name], rtol=0, atol=0)


if __name__ == "__main__":
    unittest.main()
