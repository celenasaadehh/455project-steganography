"""Automated tests for hardening.py: the team's picture method with ±1 changes instead of flips.

They check that the ±1 version still works with Member 1's unchanged reader, that it changes
exactly the same values by the same amount as today's method, that the classic detectors lose
it, and that Member 1's code is left exactly as it was.

Run from the "Member 5" folder:
    python -m unittest tests.test_hardening -v
"""
from __future__ import annotations

import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

import common  # noqa: E402  (puts Member 1, 2 and 3 on the path)
import detect  # noqa: E402
import hardening  # noqa: E402
from common import image_stego, to_bytes  # noqa: E402
from hardening import embed_pixels, flips, message_bytes, plus_minus_one  # noqa: E402

PHOTOS = ("astronaut", "coffee", "chelsea", "rocket")


def photo_tile(name: str) -> np.ndarray:
    try:
        import skimage.data
    except ImportError:
        raise unittest.SkipTest("scikit-image is not installed (pip install -r requirements.txt)")
    return np.asarray(getattr(skimage.data, name)())[:256, :256, :3].copy()


def same_salt():
    """embed() draws a random salt; fixing it makes both versions use the same route, so they can be compared."""
    return mock.patch("os.urandom", side_effect=lambda n: bytes(n))


def nearly_full(tile: np.ndarray, seed: int = 1) -> bytes:
    return np.random.default_rng(seed).integers(0, 256, message_bytes(tile, 0.20), dtype=np.uint8).tobytes()


class PlusMinusOneTests(unittest.TestCase):
    def test_member_1s_code_is_put_back(self):
        before = dict(image_stego._Spatial.__dict__)
        for block in (lambda: plus_minus_one(np.random.default_rng(1)), flips):
            with self.assertRaises(RuntimeError), block():
                self.assertIsNot(image_stego._Spatial.write, before["write"])
                raise RuntimeError("stop in the middle")
            self.assertEqual(dict(image_stego._Spatial.__dict__), before)

    def test_flips_change_only_the_last_bit(self):
        tile = photo_tile("astronaut")
        with flips():
            stego = embed_pixels(tile, nearly_full(tile)).astype(np.int16)
        changed = stego != tile
        self.assertTrue(changed.any())
        np.testing.assert_array_equal((stego ^ tile)[changed], 1)          # 100 <-> 101, never 100 -> 99

    def test_same_values_change_by_one_with_the_same_last_bit(self):
        tile = photo_tile("astronaut")
        message = nearly_full(tile)
        with same_salt():
            with flips():
                flipped = embed_pixels(tile, message).astype(np.int16)
            with plus_minus_one(np.random.default_rng(2)):
                safe = embed_pixels(tile, message).astype(np.int16)
        np.testing.assert_array_equal(flipped != tile, safe != tile)        # the same values change
        np.testing.assert_array_equal(flipped & 1, safe & 1)                # to the same last bit
        self.assertLessEqual(int(np.abs(safe - tile).max()), 1)             # by one level, like a flip
        not_a_flip = np.count_nonzero(safe != flipped) / np.count_nonzero(safe != tile)
        self.assertGreater(not_a_flip, 0.4)                                 # about half the ±1 changes differ from a flip

    def test_the_unchanged_reader_gets_the_message_back(self):
        tile = photo_tile("chelsea")
        cover = to_bytes(common.Image.fromarray(tile))
        for password in (None, "pw-hardening"):
            with self.subTest(password=password):
                with plus_minus_one(np.random.default_rng(3)):
                    stego = image_stego.embed(cover, "meet at the gate", password=password).image
                self.assertEqual(image_stego.extract(stego, password=password), b"meet at the gate")

    def test_simple_plus_minus_one_breaks_the_readers_tile_choice(self):
        # Exactly one of v+1 and v-1 keeps the top 7 bits (the ones the tile choice reads), and it is the flip.
        for v in range(1, 255):
            keeps = [w for w in (v - 1, v + 1) if w >> 1 == v >> 1]
            self.assertEqual(keeps, [v ^ 1])
        refused = 0
        with same_salt():
            for name in PHOTOS:
                tile = photo_tile(name)
                for seed in range(5):
                    with plus_minus_one(np.random.default_rng(seed), safe=False):
                        try:
                            embed_pixels(tile, nearly_full(tile))
                        except image_stego.StegoError:              # embed()'s own check caught it
                            refused += 1
        self.assertGreater(refused, 0, "simple ±1 never moved the tiles; the safe step would not be needed")

    def test_safe_plus_minus_one_is_never_refused(self):
        log = []
        with same_salt():
            for name in PHOTOS:
                tile = photo_tile(name)
                with plus_minus_one(np.random.default_rng(4), log=log):
                    embed_pixels(tile, nearly_full(tile))                    # raises if the check fails
        self.assertEqual(len(log), len(PHOTOS))
        forced = sum(e["forced_to_flip"] for e in log) / sum(e["changes"] for e in log)
        self.assertLess(forced, 0.02)                                       # almost every change stays ±1


class DetectionTests(unittest.TestCase):
    def test_classic_detectors_lose_the_plus_minus_one_version(self):
        gap = {"RS": [], "SPA": [], "WS": []}
        with same_salt():
            for name in PHOTOS:
                tile = photo_tile(name)
                message = nearly_full(tile)
                with flips():
                    flipped = embed_pixels(tile, message)
                with plus_minus_one(np.random.default_rng(5)):
                    safe = embed_pixels(tile, message)
                for detector, estimate in (("RS", detect.rs_estimate), ("SPA", detect.spa_estimate),
                                           ("WS", detect.ws_estimate)):
                    gap[detector].append(estimate(flipped) - estimate(safe))
        for detector, values in gap.items():
            with self.subTest(detector=detector):
                self.assertGreater(float(np.mean(values)), 0.03, values)    # flips read clearly higher

    def test_hcf_com_sees_heavy_plus_minus_one_noise(self):
        tile = photo_tile("astronaut")
        noisy = np.clip(tile.astype(np.int16) + np.random.default_rng(3).choice([-1, 1], tile.shape), 0, 255).astype(np.uint8)
        self.assertGreater(hardening.hcf_com_score(noisy), hardening.hcf_com_score(tile) + 0.05)
        self.assertGreater(hardening.adjacency_hcf_score(noisy), hardening.adjacency_hcf_score(tile) + 0.05)

    def test_hcf_com_on_a_black_and_white_picture_uses_one_channel(self):
        grey = photo_tile("astronaut")[:, :, 1]
        self.assertAlmostEqual(hardening.hcf_com_score(np.stack([grey] * 3, axis=-1)), hardening.hcf_com_score(grey))


class SwitchTests(unittest.TestCase):
    def test_the_switch_only_affects_the_thread_that_made_it(self):
        # The website's Testing tab switches the hiding step while a real Hide may run in another thread:
        # that other Hide must keep Member 1's own step.
        used, done, errors = [], [], []

        def write(self, data, seed, header=False):
            used.append(threading.get_ident())
            return hardening._WRITE(self, data, seed, header)

        cover = to_bytes(common.Image.fromarray(np.random.default_rng(0).integers(0, 256, (64, 64, 3), dtype=np.uint8)))
        def other_hide():
            try:
                done.append(image_stego.embed(cover, b"other thread"))
            except Exception as error:                                   # kept, so the test fails on it
                errors.append(error)

        with hardening._patched(write, hardening._RENDER):
            other = threading.Thread(target=other_hide)
            other.start()
            other.join()
            self.assertEqual((used, errors), ([], []))                   # the other thread used Member 1's step
            image_stego.embed(cover, b"this thread")
            self.assertTrue(used and set(used) == {threading.get_ident()})
        self.assertIs(image_stego._Spatial.write, hardening._WRITE)       # everything is put back
        self.assertEqual(image_stego.extract(done[0].image), b"other thread")

if __name__ == "__main__":
    unittest.main()
