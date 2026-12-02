"""Automated tests for jpeg_steganalysis.py: detecting the team's JPEG output mode.

A detector that is wrong would make the JPEG detection results meaningless, so each part is checked on
cases with a known answer: the cover is exactly the JPEG the team's code writes with nothing hidden, the
change sits only in the 4 used coefficients of the brightness (checked on the decoded picture, not through
the team's code), the transform and the 4 positions agree with Member 1's reader, calibration moves the
grid but keeps the quantisation, the Huffman-table check knows the standard tables, blockiness, the
histogram distance, the mode map and the change model match hand-computed values, the payload model reads
the true share when it is given the true cover, the Fisher discriminant never sees the photo it is tested
on, the photo bootstrap draws whole photos, and the salts can be fixed so that a run repeats exactly.

Run from the "Member 5" folder:
    python -m unittest tests.test_jpeg_steganalysis -v
"""
from __future__ import annotations

import math
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

import common  # noqa: E402  (puts Member 1, 2 and 3 on the path)
from common import image_stego, to_bytes, to_image  # noqa: E402

import jpeg_steganalysis as js  # noqa: E402

try:
    import steganalysis  # noqa: E402
except ImportError as error:  # scikit-image not installed
    steganalysis, MISSING = None, f"the photo tiles need scikit-image: {error}"
else:
    MISSING = None if common.jpeg_ready() else "Member 1's JPEG mode does not work on this computer"

PHOTOS = ("astronaut-00", "coffee-00", "chelsea-00", "rocket-00")
TILES: dict[str, np.ndarray] = {}


def setUpModule():
    if MISSING:
        raise unittest.SkipTest(MISSING)
    TILES.update(steganalysis.photo_tiles())


def png_of(name: str) -> bytes:
    return to_bytes(common.Image.fromarray(TILES[name]))


def stego_of(name: str, length: int, seed: int = 1) -> bytes:
    rng = np.random.default_rng(seed)
    message = rng.integers(0, 256, length, dtype=np.uint8).tobytes()
    with js.fixed_salts(rng):
        return image_stego.embed(png_of(name), message, output_format="JPEG").image


class JpegFileTests(unittest.TestCase):
    def test_the_cover_is_the_file_the_team_writes_with_nothing_hidden(self):
        for name in PHOTOS[:2]:
            with self.subTest(photo=name):
                # Member 1's writer: the picture's own brightness and colour planes, quality 98, full-size colour.
                expected = to_bytes(common.Image.fromarray(TILES[name]).convert("YCbCr"), "JPEG",
                                    quality=image_stego.JPEG_QUALITY, subsampling=0)
                self.assertEqual(js.jpeg_cover(png_of(name)), expected)       # no cover-source mismatch
        cover = js.jpeg_cover(png_of(PHOTOS[0]))
        again = js.jpeg_cover(cover)                                          # a JPEG upload is decoded first
        self.assertEqual(to_image(again).quantization, to_image(cover).quantization)
        self.assertEqual(to_image(again).size, to_image(cover).size)

    def test_the_change_sits_only_in_the_four_used_coefficients(self):
        name = PHOTOS[0]
        cover, stego = js.jpeg_cover(png_of(name)), stego_of(name, 10)
        before, _ = js.used_coefficients(cover)
        after, _ = js.used_coefficients(stego)
        self.assertGreater(np.mean(np.abs(after - before) > js.CHANGED), 0.5)  # the header alone uses half of them
        where = js.change_outside_used(cover, stego)
        self.assertTrue(where["colour_identical"])                             # Cb and Cr untouched
        self.assertGreater(where["share_unclipped"], 0.97)
        # Outside the 4 modes only rounding is left: the decoder's (2 x 60 / 12 per block) and the writer's
        # rounded pixels quantised again, at most about 44 per block at quality 98.
        lowest, highest = js.rounding_energy_range(cover)
        self.assertEqual(lowest, js.ROUNDING_ENERGY)
        self.assertGreater(where["outside_unclipped"], 0.75 * lowest)
        self.assertLess(where["outside_unclipped"], highest)
        other = js.change_outside_used(cover, js.resave(cover, 90))           # a change of every coefficient
        self.assertFalse(other["colour_identical"])
        self.assertLess(other["share"], 0.3)
        self.assertEqual(js.change_outside_used(cover, cover)["outside_unclipped"], 0.0)

    def test_the_four_positions_and_the_transform_agree_with_the_reader(self):
        name = PHOTOS[1]
        cover, stego = js.jpeg_cover(png_of(name)), stego_of(name, 59)
        energy = (js.block_dct(js.luminance(stego)) - js.block_dct(js.luminance(cover))) ** 2
        share = energy[:, list(js.USED_MODES)].sum() / energy.sum()
        self.assertGreater(share, 0.98)                                        # the change sits in those 4 modes
        values, steps = js.used_coefficients(cover)
        np.testing.assert_array_equal(steps, 1)                                # the reader works in DCT units
        computed = js.block_dct(js.luminance(cover))[:, list(js.USED_MODES)]
        np.testing.assert_allclose(computed, values, atol=1e-3)                # the same numbers

    def test_calibration_moves_the_grid_and_keeps_the_quantisation(self):
        cover = js.jpeg_cover(png_of(PHOTOS[2]))
        for picture in (cover, js.resave(cover, 85)):                          # 4:4:4 and 4:2:0 files
            reference = js.calibrate(picture)
            with self.subTest(quality=to_image(picture).quantization[0][1]):
                self.assertEqual(to_image(reference).size, (256 - 8, 256 - 8))
                self.assertEqual(to_image(reference).quantization, to_image(picture).quantization)
                np.testing.assert_array_equal(js.quantisation_steps(reference), js.quantisation_steps(picture))
        tiny = to_bytes(common.Image.fromarray(TILES[PHOTOS[2]][:16, :16]), "JPEG", quality=95)
        with self.assertRaises(ValueError):                                    # too small to calibrate
            js.measure(tiny)

    def test_huffman_check_knows_the_standard_tables(self):
        cover = js.jpeg_cover(png_of(PHOTOS[0]))
        # Annex K, table K.3: code lengths of the standard DC brightness table, symbols 0 to 11.
        counts, symbols = js.huffman_tables(cover)[(0, 0)]
        self.assertEqual(tuple(counts), (0, 1, 5, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0))
        self.assertEqual(tuple(symbols), tuple(range(12)))
        self.assertEqual(len(js.huffman_tables(cover)), 4)
        self.assertEqual(js.optimised_huffman(cover), 0.0)
        stego = stego_of(PHOTOS[0], 10)
        self.assertEqual(js.optimised_huffman(stego), 0.0)                     # the old C helper's fingerprint is gone
        self.assertEqual(js.optimised_huffman(js.resave(stego, 85)), 0.0)      # and a Pillow re-save has none
        optimised = to_bytes(common.Image.fromarray(TILES[PHOTOS[0]]), "JPEG", quality=95, optimize=True)
        self.assertEqual(js.optimised_huffman(optimised), 1.0)                 # other tools do it too


class DetectorTests(unittest.TestCase):
    def test_blockiness_known_answers(self):
        levels = np.random.default_rng(2).integers(0, 200, (4, 5)).astype(float)
        blocks = np.kron(levels, np.ones((8, 8)))                              # flat 8 x 8 blocks
        jumps = np.concatenate([np.abs(np.diff(levels, axis=0)).repeat(8, axis=1).ravel(),
                                np.abs(np.diff(levels, axis=1)).repeat(8, axis=0).ravel()])
        self.assertAlmostEqual(js.blockiness(blocks), jumps.mean())
        ramp = np.tile(np.arange(40.0), (32, 1))                               # +1 per column, nothing down
        self.assertAlmostEqual(js.blockiness(ramp), 4 * 32 / (3 * 40 + 4 * 32))

    def test_histogram_distance_known_answers(self):
        steps = np.array([1, 1, 2, 2])
        values = np.random.default_rng(5).integers(-20, 20, (500, 4))
        self.assertEqual(js.histogram_distance(values, values, steps), 0.0)
        self.assertAlmostEqual(js.histogram_distance(np.zeros((50, 4), int), np.full((80, 4), 20), steps), 8.0)
        half = np.vstack([np.zeros((50, 4), int), np.full((50, 4), 20)])        # half of the values moved away
        self.assertAlmostEqual(js.histogram_distance(half, np.zeros((70, 4), int), steps), 4 * 1.0)
        # Bins are in DCT units (value x step), 4 wide and centred on 0: 1 and 2 with step 2 are 2 and 4, the
        # same bin [2, 6); with step 1 they are in different bins. Values past 64 all go in the end bin.
        ones, twos = np.ones((10, 4), int), np.full((10, 4), 2)
        self.assertEqual(js.histogram_distance(ones, twos, np.full(4, 2)), 0.0)
        self.assertEqual(js.histogram_distance(ones, twos, np.ones(4, int)), 8.0)
        self.assertEqual(js.histogram_distance(np.full((10, 4), 100), np.full((10, 4), 300), steps), 0.0)

    def test_mode_map_finds_the_modes_with_extra_variance(self):
        rng = np.random.default_rng(6)
        base = rng.normal(0, 5, (32 * 32, 64))
        extra = base.copy()
        extra[:, list(js.USED_MODES)] += rng.normal(0, 20, (32 * 32, 4))

        def plane(coefficients):                                               # inverse DCT of every block
            blocks = np.einsum("uy,nuv,vx->nyx", js.DCT, coefficients.reshape(-1, 8, 8), js.DCT)
            return blocks.reshape(32, 32, 8, 8).transpose(0, 2, 1, 3).reshape(256, 256) + 128

        np.testing.assert_allclose(js.block_dct(plane(base)), base, atol=1e-9)
        np.testing.assert_allclose(js.mode_map(plane(base), plane(base)), 0.0, atol=1e-12)
        modes = js.mode_map(plane(extra), plane(base))
        self.assertEqual(set(np.argsort(-modes[1:])[:4] + 1), set(js.USED_MODES))
        self.assertGreater(js.mode_map_score(modes, 4), 2.0)                   # log(1 + 425) - log(1 + 25)
        dc_high = modes.copy()
        dc_high[0] = 100                                                       # the DC mode must be left out
        wrong = modes.copy()
        wrong[9] = 50                                                          # a mode the team does not use
        self.assertEqual(js.exactly_found(np.stack([modes, dc_high, wrong, np.zeros(64)])), 2)
        toy = np.zeros(64)
        toy[0], toy[list(js.USED_MODES)], toy[5] = 100, 1.0, 3.0
        self.assertEqual(js.mode_map_score(toy, 4), (3 + 1 + 1 + 1) / 4)
        self.assertEqual(js.mode_map_score(toy), 3.0)

    def test_change_kernel_matches_the_team_write_step(self):
        # The model: the value moves by -47 to +48 whole DCT units, then is rounded to whole steps of q.
        for (q, step), (lowest, highest) in {(1, 48): (-47, 48), (2, 48): (-23, 24), (2, 8): (-3, 4)}.items():
            shifts, chances = js.change_kernel(q, step)
            self.assertAlmostEqual(chances.sum(), 1.0)
            self.assertEqual((shifts.min(), shifts.max()), (lowest, highest))
        shifts, chances = js.change_kernel(1, 48)
        np.testing.assert_allclose(chances, 1 / 96)                            # every change from -47 to 48
        codec = image_stego._Jpeg(js.jpeg_cover(png_of(PHOTOS[0])))           # Member 1's own write step
        codec.write(np.random.default_rng(3).integers(0, 256, 63, dtype=np.uint8).tobytes(), b"test-route")
        moved = (codec.goal - codec.co).astype(np.float64)                     # what it wants minus what is there
        used = moved[moved != 0]
        self.assertTrue(((used > -48) & (used <= 48)).all())                   # in DCT units, no rounding
        self.assertAlmostEqual(float(np.abs(used).mean()), 24, delta=2.5)      # uniform: mean size 24

    def test_payload_model_reads_the_true_share_given_the_true_cover(self):
        for name in PHOTOS:
            cover = js.jpeg_cover(png_of(name))
            reference, steps = js.used_coefficients(cover)
            with self.subTest(photo=name):
                self.assertEqual(js.payload_estimate(reference, reference, steps), 0.0)
                for length in (10, 59):
                    picture, _ = js.used_coefficients(stego_of(name, length))
                    # 0.613 and 0.996. Rounding also moves the other values of a changed block a little,
                    # which reads as up to about 0.04 more.
                    self.assertAlmostEqual(js.payload_estimate(picture, reference, steps),
                                           js.designed_share(cover, length), delta=0.05)

    def test_calibrated_payload_estimate(self):
        for name in PHOTOS:
            cover = js.jpeg_cover(png_of(name))
            with self.subTest(photo=name):
                self.assertLess(abs(js.measure(cover, False)[0][js.PAYLOAD]), 0.15)
                full = js.measure(stego_of(name, 59), False)[0][js.PAYLOAD]
                self.assertAlmostEqual(full, js.designed_share(cover, 59), delta=0.1)

    def test_calibrating_a_stego_picture_keeps_much_of_the_change(self):
        # Calibration estimates a clean cover well, but not a cover with changes this large.
        cover = js.jpeg_cover(png_of(PHOTOS[0]))
        reference, steps = js.used_coefficients(cover)
        of_cover = js.used_coefficients(js.calibrate(cover))[0]
        of_stego = js.used_coefficients(js.calibrate(stego_of(PHOTOS[0], 10)))[0]
        self.assertGreater(js.histogram_distance(of_stego, reference, steps),
                           3 * js.histogram_distance(of_cover, reference, steps))

    def test_calibrated_detectors_separate_every_cover_from_its_stego(self):
        for name in PHOTOS:
            clean, _ = js.measure(js.jpeg_cover(png_of(name)), False)
            stego, _ = js.measure(stego_of(name, 10), False)
            with self.subTest(photo=name):
                for detector in (js.HISTOGRAM, js.BLOCKINESS, js.VARIANCE):
                    self.assertGreater(stego[detector], clean[detector] + 0.3, detector)
                self.assertEqual((clean[js.FORMAT], stego[js.FORMAT]), (0.0, 1.0))
                self.assertEqual((clean[js.HUFFMAN], stego[js.HUFFMAN]), (0.0, 0.0))  # no file fingerprint any more

    def test_bits_can_be_read_without_the_dither(self):
        message = b"no dither needed"
        with js.fixed_salts(np.random.default_rng(7)):
            stego = image_stego.embed(png_of(PHOTOS[3]), message, output_format="JPEG").image
        self.assertGreater(js.bits_seen_without_dither(stego, message), 0.98)


class FisherTests(unittest.TestCase):
    def test_each_photo_is_tested_once_and_never_trained_on(self):
        groups = [steganalysis.photo_of(name) for name in TILES]
        tested = []
        for train, test in js.photo_folds(groups):
            self.assertFalse({groups[i] for i in train} & {groups[i] for i in test})
            tested += list(test)
        self.assertEqual(sorted(tested), list(range(len(groups))))

    def test_fisher_scores_never_trains_on_the_rows_it_scores(self):
        rng = np.random.default_rng(8)
        groups = [f"photo{i // 3}" for i in range(30)]
        clean, stego = rng.normal(size=(30, 4)), rng.normal(size=(30, 4))
        clean[:, 0] = stego[:, 0] = np.arange(30)                              # column 0 = the tile's number
        calls, real = [], js.fisher_train

        def spy(a, b, ridge=0.01):
            trained, score = set(a[:, 0]) | set(b[:, 0]), real(a, b, ridge)

            def scorer(rows):
                calls.append((trained, set(np.asarray(rows)[:, 0])))
                return score(rows)
            return scorer

        with mock.patch.object(js, "fisher_train", spy):
            js.fisher_scores(clean, stego, groups)
        self.assertEqual(len(calls), 2 * 10)                                   # clean and stego of each photo
        for trained, scored in calls:
            self.assertFalse(trained & scored)
            self.assertEqual(len(trained), 27)                                 # every other photo
        self.assertEqual(set().union(*(s for _, s in calls)), set(range(30)))

    def test_noise_features_give_guessing_out_of_sample(self):
        # With 36 noise features and 40 tiles a side, a discriminant that saw its test rows scores ~0.9.
        rng = np.random.default_rng(0)
        groups = [f"p{i // 4}" for i in range(40)]
        clean, stego = rng.normal(size=(40, 36)), rng.normal(size=(40, 36))
        leaked = js.fisher_train(clean, stego)
        self.assertGreater(steganalysis.auc(leaked(clean), leaked(stego)), 0.85)
        self.assertLess(steganalysis.auc(*js.fisher_scores(clean, stego, groups)), 0.7)

    def test_fisher_known_answers(self):
        rng = np.random.default_rng(4)
        groups = [f"photo{i % 10}" for i in range(200)]
        clean = rng.normal(size=(200, 6))
        shifted = rng.normal(size=(200, 6)) + np.array([3, 0, 0, 0, 0, 0])
        clean_scores, stego_scores = js.fisher_scores(clean, shifted, groups)
        theory = 0.5 * (1 + math.erf(3 / 2))         # two unit normals 3 apart: AUC = Phi(3 / sqrt(2)) = 0.983
        self.assertAlmostEqual(steganalysis.auc(clean_scores, stego_scores), theory, delta=0.02)
        clean_scores, stego_scores = js.fisher_scores(clean, rng.normal(size=(200, 6)), groups)
        self.assertAlmostEqual(steganalysis.auc(clean_scores, stego_scores), 0.5, delta=0.1)   # nothing to learn


class UncertaintyTests(unittest.TestCase):
    def test_photo_bootstrap_draws_whole_photos(self):
        # Photo A: every stego tile above every clean one; photo B: the other way round. Drawing two photos
        # gives A + A (AUC 1), B + B (AUC 0) or A + B, each pair of draws with a known chance.
        groups = ["A"] * 6 + ["B"] * 6
        clean = np.r_[np.zeros(6), np.full(6, 10.0)]
        stego = np.r_[np.full(6, 5.0), np.full(6, 2.0)]
        interval = js.photo_bootstrap(clean, stego, groups)
        self.assertEqual((interval["auc_low"], interval["auc_high"]), (0.0, 1.0))
        separated = js.photo_bootstrap(np.zeros(12), np.ones(12), groups)
        self.assertEqual(separated, {"auc_low": 1.0, "auc_high": 1.0, "caught_low": 1.0, "caught_high": 1.0})
        alike = js.photo_bootstrap(np.zeros(12), np.zeros(12), [f"p{i}" for i in range(12)])
        self.assertEqual((alike["auc_low"], alike["auc_high"]), (0.5, 0.5))

    def test_best_of_many_detectors_is_higher_by_chance(self):
        rng = np.random.default_rng(9)
        self.assertEqual(js.chance_of_best(np.zeros((51, 3)), np.zeros((51, 3))), 0.5)
        one = js.chance_of_best(rng.normal(size=(51, 1)), rng.normal(size=(51, 1)), draws=400)
        many = js.chance_of_best(rng.normal(size=(51, 7)), rng.normal(size=(51, 7)), draws=400)
        self.assertTrue(0.55 < one < 0.66, one)                                # 0.5 + 1.645 x 0.057
        self.assertGreater(many, one)

    def test_fixed_salts_repeat_a_run_exactly(self):
        png, message = png_of(PHOTOS[3]), b"same salt"
        made = []
        for seed in (11, 11, 12):
            with js.fixed_salts(np.random.default_rng(seed)):
                made.append(image_stego.embed(png, message, output_format="JPEG").image)
        self.assertEqual(made[0], made[1])
        self.assertNotEqual(made[0], made[2])
        self.assertEqual(image_stego.extract(made[2]), message)
        self.assertNotIsInstance(os.urandom, mock.Mock)                        # put back afterwards
        self.assertEqual(len(os.urandom(8)), 8)


class StepSizeTests(unittest.TestCase):
    def test_a_smaller_step_makes_smaller_changes_and_is_put_back(self):
        cover = js.jpeg_cover(png_of(PHOTOS[2]))
        team = image_stego.STEP
        with self.assertRaises(RuntimeError), js.step_size(8):
            stego = image_stego.embed(png_of(PHOTOS[2]), b"small steps", output_format="JPEG").image
            self.assertEqual(image_stego.extract(stego), b"small steps")
            before, steps = js.used_coefficients(cover)
            after, _ = js.used_coefficients(stego)
            # A change from -8 to 8, plus the writer's rounding (it aims for at most 2 off the target).
            self.assertLessEqual(float(np.abs((after - before) * steps).max()), 8 + 3)
            raise RuntimeError("stop in the middle")
        self.assertEqual(image_stego.STEP, team)


if __name__ == "__main__":
    unittest.main()
