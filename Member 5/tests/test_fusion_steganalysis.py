"""Automated tests for fusion_steganalysis.py: the classic detectors combined by a learned classifier.

Run from the "Member 5" folder:
    python -m unittest tests.test_fusion_steganalysis -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

import common  # noqa: E402  (puts Member 1, 2 and 3 on the path)
import fusion_steganalysis as fusion  # noqa: E402


def photo_tiles(limit=2):
    try:
        import skimage.data  # noqa: F401
    except ImportError:
        raise unittest.SkipTest("scikit-image is not installed (pip install -r requirements.txt)")
    import steganalysis
    return steganalysis.photo_tiles(fusion.SIZE, limit)


class FisherDiscriminantTests(unittest.TestCase):
    def test_it_learns_the_direction_that_separates_two_classes(self):
        rng = np.random.default_rng(1)
        clean = rng.normal(0, 1, (200, 3))
        stego = clean + np.array([0.0, 2.5, 0.0])                     # only the second score carries the signal
        model = fusion.FisherDiscriminant().fit(clean[:100], stego[:100])
        self.assertGreater(abs(model.w[1]), 5 * max(abs(model.w[0]), abs(model.w[2])))
        self.assertGreater(float(np.mean(model.score(stego[100:]) > model.score(clean[100:]))), 0.9)

    def test_photos_never_end_up_on_both_sides(self):
        names = [f"{photo}-{k}-0" for photo in ("astronaut", "coffee", "camera", "moon", "grass", "retina", "cell")
                 for k in range(4)]
        folds = fusion.photo_folds(names, folds=3)
        self.assertEqual(set().union(*folds), {n.split("-")[0] for n in names})
        for a in range(len(folds)):
            for b in range(a + 1, len(folds)):
                self.assertFalse(folds[a] & folds[b])

    def test_evaluation_rewards_a_signal_and_ignores_noise(self):
        rng = np.random.default_rng(2)
        names = [f"photo{p}-{k}-0" for p in range(10) for k in range(10)]
        clean = rng.normal(0, 1, (100, len(fusion.DETECTORS)))
        stego = clean.copy()
        stego[:, 3] += 3                                              # "WS" sees everything
        measured = fusion.evaluate(names, clean, stego)
        self.assertGreater(measured["Fusion"][0], 0.95)
        self.assertGreater(measured["WS"][0], 0.95)
        self.assertAlmostEqual(measured["RS analysis"][0], 0.5, delta=0.01)   # identical scores: ties count half


class PictureTests(unittest.TestCase):
    def test_seven_finite_scores_for_every_picture(self):
        for name, tile in photo_tiles().items():
            with self.subTest(tile=name):
                scores = fusion.features(tile)
                self.assertEqual(scores.shape, (len(fusion.DETECTORS),))
                self.assertTrue(np.all(np.isfinite(scores)))

    def test_message_is_capped_at_what_the_team_can_hide(self):
        tiles = photo_tiles(1)
        grey = tiles["camera-0-0"]                                    # black-and-white: one value per pixel
        size = fusion.message_size(grey, 0.2)
        self.assertLess(size, int(0.2 * 128 * 128 / 8))
        rng = np.random.default_rng(3)
        for method in fusion.METHODS:
            with self.subTest(method=method):
                stego = fusion.stego_version(method, grey, 0.2, rng)
                self.assertEqual(stego.shape, grey.shape)
                self.assertLessEqual(int(np.abs(stego.astype(int) - grey).max()), 1)


if __name__ == "__main__":
    unittest.main()
