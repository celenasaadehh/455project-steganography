"""Automated tests for pooled_steganalysis.py: how big is the message, and many pictures from one sender.

Each test checks a part of the experiment that has a known answer. Message size: the true size counts
the 47 bytes written with every message; matrix embedding changes 7 values for every 24 hidden bits;
the estimators read plain LSB at about its true size, the team's flips at well under it and safe ±1 at
about zero; the bias correction never looks at the photo being measured; and the summary tables give
the right ratios on hand-made rows. Pooling: tiles are spread over each photo; pools never repeat a
tile and keep the photos of the clean and stego sides apart; leaving a photo out keeps every other pool
as it was; averaging independent pictures follows the square root law, while pictures that share a
photo pool less well, and the median of a pool is not dragged by a few extreme pictures as the mean is;
the jackknife, the sign-flip test, the sign tests and the "pictures needed" ranges give their textbook
answers on made-up numbers; a fixed batch with data in a quarter of its pictures moves the mean but not
the median; and spreading a fixed total follows the square root law for the mean. The leak: WS reads a
channel of zeros as fully hidden data after one 0 -> 1 change, changes at 0 and 255 are counted in the
cover, the leak sits in the tiles WS can barely read, and the "no forced flips" variant leaves 0 and
255 alone where it can, while Member 1's unchanged reader still gets the message back. JPEG output is
not used by the experiment, so the JPEG helper is not needed.

Run from the "Member 5" folder:
    python -m unittest tests.test_pooled_steganalysis -v
"""
from __future__ import annotations

import statistics
import sys
import unittest
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

import common  # noqa: E402  (puts Member 1, 2 and 3 on the path)

try:
    import skimage.data  # noqa: F401,E402
except ImportError:
    raise unittest.SkipTest("scikit-image is not installed (pip install -r requirements.txt)")

import hardening  # noqa: E402
import pooled_steganalysis as ps  # noqa: E402
import steganalysis  # noqa: E402
from common import image_stego, to_bytes  # noqa: E402
from detect import ws_estimate  # noqa: E402

PHOTOS = ("rocket-00", "coffee-00", "camera-00", "brick-00")   # two colour, two black-and-white tiles
NORMAL = statistics.NormalDist()


@lru_cache(maxsize=None)
def tiles_256() -> dict[str, np.ndarray]:
    return steganalysis.photo_tiles()


@lru_cache(maxsize=None)
def tiles_128() -> dict[str, np.ndarray]:
    return ps.pool_tiles()


def saturated_tiles() -> dict[str, np.ndarray]:
    """The 128 x 128 tiles with pure black or white areas (at least 1% of values at 0 or 255), as in the experiment."""
    return {n: p for n, p in tiles_128().items() if ps.saturation(p) >= ps.SATURATED}


def darkest_tile() -> np.ndarray:
    """The top-left corner of the retina photo: an eye on a pure black background (38% of values are 0)."""
    return tiles_128()["retina-0-0"]


def size_ratio(method: str, name: str, rate: float, estimator, seed: int = 1) -> float:
    """Estimated / true size, with the tile's own clean reading taken off (the estimator's response alone)."""
    tile = tiles_256()[name]
    stego = ps.make_stego(method, tile, rate, np.random.default_rng(seed))
    return (estimator(stego) - estimator(tile)) * ps.values(tile).size / 8 / ps.hidden_bytes(tile, rate)


def one_tile_photos(count: int) -> list[str]:
    """Made-up photos with one tile each, so the pictures of a pool are independent."""
    return [f"photo{i}" for i in range(count)]


class SizeTests(unittest.TestCase):
    def test_true_size_counts_the_header_and_check_value(self):
        self.assertEqual(ps.OVERHEAD, 47)                                   # 43-byte header + CRC-32
        colour, grey = tiles_256()["rocket-00"], tiles_256()["camera-00"]
        self.assertFalse(steganalysis.is_grey(colour))
        self.assertTrue(steganalysis.is_grey(grey))
        self.assertEqual(ps.hidden_bytes(colour, 0.1), 2457 + 47)          # 0.1 x 256 x 256 x 3 / 8 = 2457.6
        self.assertEqual(ps.hidden_bytes(grey, 0.1), 819 + 47)             # 0.1 x 256 x 256 / 8 = 819.2
        # A "0.02" message in a 128 x 128 tile really hides more: (122 + 47) x 8 / 49,152 and (40 + 47) x 8 / 16,384.
        self.assertAlmostEqual(ps.hidden_rate(3 * 128 * 128, 0.02), 0.0275, places=4)
        self.assertAlmostEqual(ps.hidden_rate(128 * 128, 0.02), 0.0425, places=4)

    def test_matrix_embedding_changes_7_values_in_24_hidden_bits(self):
        tile = tiles_256()["rocket-00"]
        bits = 8 * ps.hidden_bytes(tile, 0.2)
        for method, expected in ((ps.FLIPS, 7 / 24), (ps.SAFE, 7 / 24), (ps.LSB, 0.5)):
            with self.subTest(method=method):
                stego = ps.make_stego(method, tile, 0.2, np.random.default_rng(2))
                self.assertAlmostEqual(np.count_nonzero(stego != tile) / bits, expected, delta=0.015)

    def test_estimators_read_plain_lsb_at_about_its_size(self):
        for estimator, (low, high) in ((ps.rs_estimate, (0.8, 1.25)), (ps.spa_estimate, (0.8, 1.25)),
                                       (ps.ws_estimate, (0.8, 1.35))):
            ratios = [size_ratio(ps.LSB, name, 0.2, estimator) for name in PHOTOS]
            with self.subTest(estimator=estimator.__name__):
                self.assertTrue(low < statistics.median(ratios) < high, ratios)

    def test_flips_read_low_and_safe_plus_minus_one_reads_about_zero(self):
        flips = [size_ratio(ps.FLIPS, name, 0.2, ws_estimate) for name in PHOTOS]
        safe = [size_ratio(ps.SAFE, name, 0.2, ws_estimate) for name in PHOTOS]
        self.assertTrue(0.3 < statistics.median(flips) < ps.MATRIX_SHARE + 0.15, flips)   # theory: 7/12
        self.assertLess(abs(statistics.median(safe)), 0.1, safe)

    def test_estimated_bytes(self):
        row = {"WS stego": 0.1, "colour_values": 80_000}
        self.assertAlmostEqual(ps.estimated_bytes(row, "WS"), 1000)        # 0.1 x 80,000 / 8
        self.assertAlmostEqual(ps.estimated_bytes(row, "WS", bias=0.05), 500)

    def test_bias_correction_never_uses_the_photo_itself(self):
        def reading(value):
            return {estimator: value for estimator in ps.ESTIMATORS}

        clean = {"grass-00": reading(0.3), "grass-01": reading(0.3), "moon-00": reading(0.0), "coins-00": reading(0.02)}
        bias = ps.bias_without_photo(clean)
        self.assertAlmostEqual(bias[("grass", "WS")], 0.01)                 # median of moon and coins only
        self.assertAlmostEqual(bias[("moon", "WS")], 0.3)                   # median of 0.3, 0.3, 0.02

    def test_size_summary_divides_by_everything_hidden(self):
        # Two tiles of 8,000 values that hide 100 bytes (53 of message + 47) and read 0.1, so 100 bytes: ratio 1.
        # Clean readings: 0.02 on photo a, 0.04 on photo b, so the bias learned without a is 0.04 and without b 0.02.
        clean = {"a-00": {e: 0.02 for e in ps.ESTIMATORS}, "b-00": {e: 0.04 for e in ps.ESTIMATORS}}
        rows = [{"tile": t, "photo": t[0], "method": m, "bits_per_colour_value": r, "colour_values": 8000,
                 "message_bytes": 53, "true_hidden_bytes": 100, "values_changed": 240,
                 **{f"{e} stego": 0.1 for e in ps.ESTIMATORS}}
                for m in ps.METHODS for r in ps.SIZE_RATES for t in clean]
        summary = ps.size_summary(rows, clean)
        self.assertEqual(len(summary), len(ps.METHODS) * len(ps.SIZE_RATES) * len(ps.ESTIMATORS))
        for row in summary:
            self.assertEqual((row["ratio_median"], row["ratio_q25"], row["ratio_q75"]), (1.0, 1.0, 1.0))
            self.assertEqual(row["estimated_bytes_median"], 100)
            self.assertEqual(row["true_hidden_bytes_median"], 100)
            self.assertAlmostEqual(row["ratio_after_bias_median"], 0.7)     # (0.1 - 0.04 or 0.02) x 1000 / 100: 0.6, 0.8
            self.assertAlmostEqual(row["changes_per_hidden_bit"], 0.3)      # 240 / 800
            self.assertAlmostEqual(row["ratio_in_theory"], round(ps.THEORY[row["method"]], 3))

    def test_bias_and_saturation_tables_on_known_readings(self):
        tiles = {"a-00": np.full((16, 16, 3), 100, np.uint8), "b-00": np.full((16, 16, 3), 100, np.uint8),
                 "c-00": np.zeros((16, 16, 3), np.uint8)}
        clean = {"a-00": {e: 0.01 for e in ps.ESTIMATORS}, "b-00": {e: 0.03 for e in ps.ESTIMATORS},
                 "c-00": {e: 0.2 for e in ps.ESTIMATORS}}
        for row in ps.bias_table(tiles, clean):
            self.assertEqual((row["median_clean_reading"], row["highest"], row["highest_tile"]), (0.03, 0.2, "c-00"))
            self.assertEqual(row["median_clean_reading_in_bytes"], 1)       # median of 0.32, 0.96, 6.4 bytes (256 values)
        rows = [{"tile": t, "method": m, "bits_per_colour_value": r, "share_at_0_or_255": ps.saturation(tiles[t]),
                 "colour_values": 256, "true_hidden_bytes": 10, **{f"{e} stego": 0.3 if t == "c-00" else 0.1
                                                                    for e in ps.ESTIMATORS}}
                for m in (ps.FLIPS, ps.SAFE) for r in ps.SIZE_RATES for t in tiles]
        table = ps.saturation_table(rows)
        black = [r for r in table if r["tiles"].startswith("at least")]
        other = [r for r in table if r["tiles"] == "the other tiles"]
        self.assertTrue(all(r["tile_count"] == 1 and r["ratio_median_at_0.02"] == 0.96 for r in black))   # 0.3 x 256 / 8 / 10
        self.assertTrue(all(r["tile_count"] == 2 and r["ratio_median_at_0.2"] == 0.32 for r in other))


class PoolTests(unittest.TestCase):
    def test_tiles_are_spread_over_each_photo(self):
        tiles = tiles_128()
        self.assertEqual(len(tiles), 205)
        retina = [tuple(int(x) for x in n.split("-")[1:]) for n in tiles if steganalysis.photo_of(n) == "retina"]
        self.assertEqual(len(retina), ps.POOL_TILES_PER_PHOTO)
        # 16 of the 11 x 11 tiles, at equal steps: every row and every column of the photo is used, where the
        # first 16 in reading order would be rows 0 and 1 only (the black border).
        self.assertEqual({r for r, _ in retina}, set(range(11)))
        self.assertEqual({c for _, c in retina}, set(range(11)))
        self.assertIn((0, 0), retina)
        self.assertIn((10, 10), retina)
        self.assertEqual(sum(steganalysis.photo_of(n) == "chelsea" for n in tiles), 6)   # small photos keep every tile

    def test_splits_keep_every_photo_on_one_side(self):
        photos = [steganalysis.photo_of(n) for n in tiles_128()]
        splits = ps.photo_splits(photos, 300, np.random.default_rng(3))
        clean_counts = set()
        for clean, stego in splits:
            clean_photos, stego_photos = {photos[i] for i in clean}, {photos[i] for i in stego}
            self.assertFalse(clean_photos & stego_photos)
            self.assertEqual(sorted(np.concatenate([clean, stego])), list(range(len(photos))))
            self.assertGreaterEqual(min(clean.size, stego.size), max(ps.POOL_SIZES))
            clean_counts.add(len(clean_photos))
        self.assertEqual(clean_counts, {7, 8})                               # the odd photo goes either way
        with self.assertRaises(ValueError):
            ps.photo_splits(["only"] * 4, 5, np.random.default_rng(3))      # one photo cannot be split

    def test_pools_never_repeat_a_tile(self):
        side = np.array([3, 8, 11, 20, 21, 40, 77])
        pools = ps.draw_pools(side, 5, 200, np.random.default_rng(4))
        self.assertEqual(pools.shape, (200, 5))
        for pool in pools:
            self.assertEqual(len(set(pool)), 5)
            self.assertTrue(set(pool) <= set(side))
        whole = ps.draw_pools(side, side.size, 10, np.random.default_rng(5))
        for pool in whole:
            self.assertEqual(sorted(pool), sorted(side))
        with self.assertRaises(ValueError):
            ps.draw_pools(side, 8, 2, np.random.default_rng(5))             # 8 different tiles from 7

    def test_leaving_a_photo_out_keeps_every_other_pool(self):
        photos = [f"p{i // 5}" for i in range(40)]                          # 8 photos of 5 tiles
        rng = np.random.default_rng(17)
        splits = ps.photo_splits(photos, 30, rng)
        sides = ps.side_masks(splits, len(photos))
        keys = ps.pool_keys(len(splits), len(photos), rng, pools=20)
        full = ps.draws_from_keys(keys, sides, 6, None)
        without = ps.draws_from_keys(keys, sides, 6, np.array(photos) != "p3")
        where = np.array(photos)
        for side in range(2):
            for s, (pools, fewer) in enumerate(zip(full[side], without[side])):
                for pool, other in zip(pools, fewer):
                    self.assertEqual(len(set(pool)), 6)
                    self.assertTrue(sides[side, s, pool].all())              # every tile from the right side
                    self.assertNotIn("p3", where[other])
                    if "p3" not in where[pool]:
                        self.assertEqual(sorted(pool), sorted(other))       # untouched pools stay the same
        with self.assertRaises(ValueError):
            ps.draws_from_keys(keys, sides, 30, None)                        # more than a side holds

    def test_independent_pictures_follow_the_square_root_law(self):
        # Every tile its own photo, readings N(0, 1), hidden data adds 0.25: the AUC of K pictures is
        # Phi(0.25 x sqrt(K) / sqrt(2)), which the square root law prediction gives from K = 1.
        rng = np.random.default_rng(6)
        clean = rng.normal(0, 1, 2000)
        stego = clean + 0.25
        splits = ps.photo_splits(one_tile_photos(2000), 120, rng)
        one = ps.pooled_auc(clean, stego, ps.pool_draws(splits, 1, rng))["auc"]
        for k in (1, 10, 50):
            measured = ps.pooled_auc(clean, stego, ps.pool_draws(splits, k, rng))["auc"]
            with self.subTest(k=k):
                self.assertAlmostEqual(measured, NORMAL.cdf(0.25 * np.sqrt(k / 2)), delta=0.03)
                self.assertAlmostEqual(measured, ps.independent_auc(one, k), delta=0.04)

    def test_pictures_from_the_same_photos_pool_less_well(self):
        # Ten photos of 100 tiles; each photo shifts all its readings by its own amount, as lighting and
        # texture do. Averaging 50 tiles from a few photos cannot remove that, so the AUC stays far below
        # the square root law prediction.
        rng = np.random.default_rng(7)
        photos = [f"photo{i}" for i in range(10) for _ in range(100)]
        clean = np.repeat(rng.normal(0, 1, 10), 100) + rng.normal(0, 1, 1000)
        stego = clean + 0.25
        splits = ps.photo_splits(photos, 300, rng)
        one = ps.pooled_auc(clean, stego, ps.pool_draws(splits, 1, rng))["auc"]
        fifty = ps.pooled_auc(clean, stego, ps.pool_draws(splits, 50, rng))
        self.assertGreater(ps.independent_auc(one, 50), 0.75)
        self.assertLess(fifty["auc"], ps.independent_auc(one, 50) - 0.1)
        self.assertLess(fifty["split_auc_q05"], 0.2)                         # single splits swing from
        self.assertGreater(fifty["split_auc_q95"], 0.8)                      # nearly 0 to nearly 1

    def test_pooled_auc_of_single_pictures_is_the_usual_auc(self):
        clean, stego = np.array([0.0, 1.0, 2.0, 2.0]), np.array([1.0, 2.0, 3.0, 9.0])
        draws = (np.array([[[0], [1], [2], [3]]]), np.array([[[0], [1], [2], [3]]]))   # one split, pools of 1 picture
        for pool in (np.mean, np.median):
            self.assertAlmostEqual(ps.pooled_auc(clean, stego, draws, pool)["auc"], steganalysis.auc(clean, stego))

    def test_the_median_ignores_a_few_extreme_pictures(self):
        # 5% of the pictures read 20 higher whether clean or not (like grass and gravel). They drag the mean of
        # 20 pictures around, so mean pooling barely gains; the median of 20 pictures is not moved by them.
        # The median of 20 normal readings has a spread of sqrt(pi / (2 x 20)), so its AUC for a shift of 0.3
        # is Phi(0.3 / (sqrt(2) x sqrt(pi / 40))) = 0.775.
        rng = np.random.default_rng(16)
        clean = rng.normal(0, 1, 2000) + 20 * (rng.random(2000) < 0.05)
        stego = clean + 0.3
        splits = ps.photo_splits(one_tile_photos(2000), 100, rng)
        draws = ps.pool_draws(splits, 20, rng)
        mean, median = (ps.pooled_auc(clean, stego, draws, pool)["auc"] for pool in (np.mean, np.median))
        expected = NORMAL.cdf(0.3 / (np.sqrt(2) * np.sqrt(np.pi / 40)))
        self.assertAlmostEqual(median, expected, delta=0.04)
        self.assertGreater(median - mean, 0.12)

    def test_no_hidden_data_stays_at_guessing(self):
        rng = np.random.default_rng(8)
        photos = [steganalysis.photo_of(n) for n in tiles_128()]
        clean = rng.normal(0, 1, len(photos))
        splits = ps.photo_splits(photos, 300, rng)
        for k in (1, 50):
            with self.subTest(k=k):
                self.assertAlmostEqual(ps.pooled_auc(clean, clean, ps.pool_draws(splits, k, rng))["auc"], 0.5, delta=0.06)

    def test_a_median_misses_data_hidden_in_a_quarter_of_a_fixed_batch(self):
        # Ker's batch: 20 pictures are sent, data in 5 of them. Clean pictures read 0, pictures with data 1.
        pools = np.arange(40).reshape(2, 1, 20)                             # two splits, one pool of 20 each
        clean, stego = np.zeros(40), np.ones(40)
        self.assertTrue(np.allclose(ps.pooled_scores(stego, pools, np.mean, 5, clean), 0.25))
        self.assertTrue(np.allclose(ps.pooled_scores(stego, pools, np.median, 5, clean), 0.0))
        self.assertTrue(np.allclose(ps.pooled_scores(stego, pools, np.median, 10, clean), 0.5))
        self.assertTrue(np.allclose(ps.pooled_scores(stego, pools, np.median, 20, clean), 1.0))
        draws = (pools, pools)
        self.assertEqual(ps.pooled_auc(clean, stego, draws, np.mean, used=5)["auc"], 1.0)
        self.assertEqual(ps.pooled_auc(clean, stego, draws, np.median, used=5)["auc"], 0.5)   # a tie: no evidence

    def test_prediction_and_pictures_needed(self):
        self.assertAlmostEqual(ps.independent_auc(0.5, 100), 0.5)
        self.assertAlmostEqual(ps.independent_auc(NORMAL.cdf(0.5), 4), NORMAL.cdf(1.0))     # z doubles with K = 4
        self.assertEqual(ps.pictures_needed_if_independent(NORMAL.cdf(0.5), NORMAL.cdf(1.0) - 1e-9), "4")
        self.assertEqual(ps.pictures_needed_if_independent(0.49, 0.9), "never")
        self.assertEqual(ps.pictures_needed_if_independent(0.501, 0.9), "more than 1000")
        self.assertEqual(ps.pictures_needed({1: 0.6, 5: 0.8, 10: 0.91}, 0.9), "6 to 10")       # not at 5, but at 10
        self.assertEqual(ps.pictures_needed({1: 0.6, 2: 0.95}, 0.9), "2")
        self.assertEqual(ps.pictures_needed({1: 0.95, 2: 0.99}, 0.9), "1")
        self.assertEqual(ps.pictures_needed({1: 0.6, 5: 0.8, 10: 0.85}, 0.9), "more than 10")

    def test_jackknife_of_three_photos(self):
        result = ps.jackknife({"a": 0.6, "b": 0.7, "c": 0.8})
        self.assertAlmostEqual(result["photo_se"], round(np.sqrt(2 / 3 * 0.02), 3))       # sqrt((n-1)/n x sum of squares)
        self.assertEqual((result["auc_lowest_without_one_photo"], result["photo_left_out_for_lowest"]), (0.6, "a"))
        self.assertEqual((result["auc_highest_without_one_photo"], result["photo_left_out_for_highest"]), (0.8, "c"))

    def test_pooled_detection_follows_the_law_on_independent_pictures(self):
        rng = np.random.default_rng(18)
        clean = {"WS": rng.normal(0, 1, 400), "SPA": rng.normal(0, 1, 400)}
        stego = {(ps.LSB, 0.02, "WS"): clean["WS"] + 0.3, (ps.FLIPS, 0.02, "SPA"): clean["SPA"] + 0.1}
        half = np.arange(400) % 2 == 0
        rows, loo, side = ps.pooled_detection(one_tile_photos(400), clean, stego, rng, {"even tiles": half},
                                              leave_one_out=False, split_count=60, pools=40)
        self.assertEqual(side, 200)
        self.assertEqual(loo, {})
        self.assertEqual({r["pictures_used"] for r in rows}, {ps.ALL_TILES, "even tiles"})
        for row in rows:
            one = next(r["auc"] for r in rows if (r["pictures_used"], r["method"], r["detector"], r["pictures"])
                       == (row["pictures_used"], row["method"], row["detector"], 1))
            self.assertEqual(row["auc_if_independent"], round(ps.independent_auc(one, row["pictures"]), 3))
            self.assertLessEqual(row["split_auc_q05"], row["auc"])
            self.assertLessEqual(row["auc"], row["split_auc_q95"])
        at_50 = next(r for r in rows if (r["pictures_used"], r["detector"], r["pictures"]) == (ps.ALL_TILES, "WS mean", 50))
        self.assertAlmostEqual(at_50["auc"], NORMAL.cdf(0.3 * np.sqrt(50 / 2)), delta=0.03)

    def test_pooled_detection_leaves_each_photo_out(self):
        rng = np.random.default_rng(19)
        photos = [p for p in ("retina", "moon", "grass", "coins", "rocket", "clock") for _ in range(20)]
        clean = {"WS": rng.normal(0, 1, 120), "SPA": rng.normal(0, 1, 120)}
        stego = {(ps.SAFE, 0.05, "WS"): clean["WS"] + 0.5}
        rows, loo, side = ps.pooled_detection(photos, clean, stego, rng, split_count=40, pools=20)
        self.assertEqual(set(loo), set(photos))
        self.assertEqual(side, 60)                                            # 3 photos of 20 tiles on each side
        for row in [r for r in rows if r["pictures_used"] == ps.ALL_TILES]:
            key = (row["method"], row["bits_per_colour_value"], row["detector"], row["pictures"])
            if all(key in by_photo for by_photo in loo.values()):
                self.assertEqual(row["photo_se"], ps.jackknife({p: loo[p][key] for p in loo})["photo_se"])
                self.assertLessEqual(row["auc_lowest_without_one_photo"], row["auc_highest_without_one_photo"])
            else:
                self.assertEqual(row["photo_se"], "")                       # 50 tiles do not fit without a photo
        without = [r for r in rows if r["pictures_used"] == ps.WITHOUT_DARK]
        self.assertTrue(without)
        for row in without:
            self.assertEqual(row["auc"], loo["retina"][(row["method"], row["bits_per_colour_value"], row["detector"],
                                                        row["pictures"])])

    def test_needed_table_gives_ranges_and_the_law(self):
        aucs = {1: 0.6, 2: 0.62, 5: 0.7, 10: 0.8, 20: 0.92, 50: 0.97}
        rows = [{"pictures_used": ps.ALL_TILES, "method": ps.FLIPS, "bits_per_colour_value": 0.02, "detector": "WS median",
                 "pictures": k, "auc": a, "photo_se": 0.01, "auc_if_independent": 0.5} for k, a in aucs.items()]
        loo = {"a": {(ps.FLIPS, 0.02, "WS median", k): (0.95 if k >= 5 else 0.6) for k in aucs},
               "b": {(ps.FLIPS, 0.02, "WS median", k): 0.6 for k in aucs}}
        (row,) = ps.needed_table(rows, loo)
        self.assertEqual(row["pictures_for_auc_0.75"], "6 to 10")
        self.assertEqual(row["pictures_for_auc_0.9"], "11 to 20")
        self.assertEqual(row["pictures_for_auc_0.9_if_independent"], "26")        # (1.2816 / 0.2533)^2 = 25.6
        self.assertEqual(row["pictures_for_auc_0.9_fewest_without_one_photo"], "3 to 5")
        self.assertEqual(row["pictures_for_auc_0.9_most_without_one_photo"], "more than 50")
        self.assertEqual((row["hidden_bits_per_value_colour_tile"], row["hidden_bits_per_value_grey_tile"]),
                         (0.0275, 0.0425))
        self.assertEqual((row["auc_largest_pool"], row["largest_pool"]), (0.97, 50))


class TestsOfTheTests(unittest.TestCase):
    def test_sign_flip_test(self):
        rng = np.random.default_rng(20)
        clean = {"WS": rng.normal(0, 1, 300), "SPA": rng.normal(0, 1, 300)}
        stego = {(ps.LSB, 0.1, "WS"): clean["WS"] + 0.5,            # a shift in one direction: caught
                 (ps.SAFE, 0.1, "WS"): clean["WS"].copy()}          # no change at all: every random sign gives the same
        table = ps.sign_flip_table(one_tile_photos(300), clean, stego, rng, k=10, split_count=40, count=30)
        shifted = next(r for r in table if r["method"] == ps.LSB and r["detector"] == "WS mean")
        self.assertAlmostEqual(shifted["auc"], NORMAL.cdf(0.5 * np.sqrt(10 / 2)), delta=0.05)   # 0.87
        self.assertEqual(shifted["p_value"], round(1 / 31, 3))                 # the smallest possible with 30 draws
        self.assertTrue(0.3 < shifted["auc_with_random_signs_q05"] < 0.5 < shifted["auc_with_random_signs_q95"] < 0.7)
        for row in [r for r in table if r["method"] == ps.SAFE]:
            self.assertEqual(row["auc_with_random_signs_q05"], row["auc"])
            self.assertEqual(row["auc_with_random_signs_q95"], row["auc"])
            self.assertEqual(row["p_value"], 1.0)

    def test_sign_tests_per_tile_and_per_photo(self):
        names = [f"{p}-0-{i}" for p in "abcde" for i in range(2)]             # 5 photos of 2 tiles
        clean = {"WS": np.zeros(10)}
        shift = np.array([1, 1, 1, 1, 1, 1, 1, -1, -1, -1], float)          # 7 of 10 tiles up; photos a, b, c up
        (row,) = ps.shift_table(names, clean, {(ps.SAFE, 0.05, "WS"): shift})
        self.assertEqual((row["tiles"], row["tiles_higher"]), (10, 7))
        self.assertAlmostEqual(row["p_value_tiles"], 0.3438, places=4)         # two-sided binomial, 7 of 10
        self.assertEqual((row["photos"], row["photos_higher"]), (5, 3))       # photo d: one up, one down = median 0
        self.assertAlmostEqual(row["p_value_photos"], 0.625)                   # 3 of the 4 photos that moved: 10 / 16
        self.assertEqual((row["mean_shift"], row["median_shift"]), (0.4, 1.0))

    def test_spread_plan_keeps_the_hidden_total(self):
        plan = ps.spread_plan()
        for (setting, total) in {(s["setting"], s["total"]) for s in plan}:
            steps = [s for s in plan if (s["setting"], s["total"]) == (setting, total)]
            self.assertEqual([s["rate"] for s in steps], list(ps.SPREAD_RATES))
            for step in steps:
                self.assertAlmostEqual(step["rate"] * step["pictures_with_data"], total * ps.SPREAD_RATES[0])
                self.assertEqual(step["pictures_seen"], ps.BATCH if setting == ps.FIXED_BATCH else step["pictures_with_data"])
        self.assertEqual(sorted(s["pictures_with_data"] for s in plan if s["setting"] == ps.ONLY_DATA), [1, 2, 4, 10, 20, 40])
        # The thinnest spread still holds the header in a grey 128 x 128 tile; 0.02 would not.
        grey = tiles_128()["camera-0-0"]
        self.assertEqual(ps.make_stego(ps.FLIPS, grey, 0.025, np.random.default_rng(21), hidden=True).shape, grey.shape)
        with self.assertRaises(image_stego.CapacityError):
            ps.make_stego(ps.FLIPS, grey, 0.02, np.random.default_rng(21), hidden=True)

    def test_spreading_follows_the_law_for_the_mean(self):
        # Readings N(0, 1), and hidden data adds 10 x its rate: a linear reader, independent pictures.
        rng = np.random.default_rng(22)
        clean = {"WS": rng.normal(0, 1, 400)}
        stego = {(m, r, "WS"): clean["WS"] + 10 * r for m in ps.POOL_METHODS for r in ps.SPREAD_RATES}
        rows = [r for r in ps.spreading_detection(one_tile_photos(400), clean, stego, rng, leave_one_out=False,
                                                  split_count=80, pools=40) if r["method"] == ps.LSB]
        for row in rows:
            self.assertAlmostEqual(row["auc_ws_mean"], row["auc_ws_mean_if_independent"], delta=0.04)
        batch = [r["auc_ws_mean"] for r in rows if r["setting"] == ps.FIXED_BATCH]
        self.assertAlmostEqual(batch[0], NORMAL.cdf(0.25 * np.sqrt(20 / 2)), delta=0.04)    # mean shift 5 x 1 / 20
        self.assertLess(max(batch) - min(batch), 0.05)                       # where the data sits does not matter
        alone = [r["auc_ws_mean"] for r in rows if r["setting"] == ps.ONLY_DATA and r["total_hidden"].startswith("1 ")]
        self.assertGreater(alone[0], alone[1] + 0.03)                        # thinner spread, weaker evidence
        self.assertGreater(alone[1], alone[2] + 0.03)


class LeakTests(unittest.TestCase):
    def test_ws_reads_a_channel_of_zeros_as_fully_hidden_after_one_change(self):
        # WS gives values of 0 no weight, so a channel of zeros reads 0. After a few separate 0 -> 1 changes, the
        # only values it weighs are those 1s, each leaning fully towards its flipped partner 0: the channel
        # reads 2 x 1 = 2, and the whole tile 2 / 3 more, whatever the number of changes.
        rng = np.random.default_rng(23)
        tile = rng.integers(60, 200, (64, 64, 3), dtype=np.uint8)
        tile[:, :, 1] = 0
        for count in (1, 5):
            changed = tile.copy()
            changed[10:10 + 8 * count:8, 20, 1] = 1
            with self.subTest(changes=count):
                self.assertAlmostEqual(ws_estimate(changed) - ws_estimate(tile), 2 / 3, places=9)
        self.assertEqual(ps.ws_readable_share(tile), 0.0)
        self.assertAlmostEqual(ps.ws_readable_share(darkest_tile()), 0.002, delta=0.001)    # green: 99.8% zeros

    def test_changes_at_0_and_255_are_counted_in_the_cover(self):
        rng = np.random.default_rng(24)
        tiles = {"black-0-0": rng.choice(np.array([0, 255], np.uint8), (64, 64, 3)),   # every value is 0 or 255
                 "grey-0-0": rng.integers(60, 200, (64, 64, 3), dtype=np.uint8)}       # none is
        names, clean, stego, changes = ps.pool_scores(tiles, rng, rates=(0.05,))
        self.assertEqual(names, list(tiles))
        self.assertEqual(set(stego), {(m, 0.05, r) for m in ps.POOL_METHODS for r in ps.POOL_READINGS})
        for method in ps.POOL_METHODS:
            changed, at_edge = changes[(method, 0.05)]
            with self.subTest(method=method):
                self.assertGreater(changed[0], 0)
                self.assertEqual(at_edge[0], changed[0])          # in the cover they were all 0 or 255 (now 1 or 254)
                self.assertEqual(at_edge[1], 0)

    def test_boundary_table_on_known_counts(self):
        tiles = {"dark-0-0": np.zeros((16, 16, 3), np.uint8), "plain-0-0": np.full((16, 16, 3), 90, np.uint8),
                 "plain-0-1": np.full((16, 16, 3), 91, np.uint8)}
        names = list(tiles)
        clean = {"WS": np.array([0.0, 0.1, 0.2])}
        stego, changes = {}, {}
        for method in (ps.FLIPS, ps.SAFE, ps.NO_FORCED):
            for rate in ps.POOL_RATES:
                stego[(method, rate, "WS")] = clean["WS"] + np.array([0.6, 0.06, -0.08])
                changes[(method, rate)] = (np.array([100, 40, 60]), np.array([30, 0, 0]))
        table = ps.boundary_table(tiles, names, clean, stego, changes)
        dark = next(r for r in table if r["tiles"].startswith("all tiles with") and r["method"] == ps.SAFE)
        other = next(r for r in table if r["tiles"] == "the other tiles" and r["method"] == ps.SAFE)
        self.assertEqual((dark["tile_count"], dark["share_of_changes_at_0_or_255"], dark["largest_shift_tile"]),
                         (1, 0.3, "dark-0-0"))
        self.assertEqual((other["tile_count"], other["share_of_changes_at_0_or_255"]), (2, 0.0))
        self.assertAlmostEqual(other["mean_ws_shift"], -0.01)
        self.assertEqual((other["tiles_with_ws_shift_above_0.05"], other["tiles_with_ws_shift_below_-0.05"]), (1, 1))
        self.assertEqual((other["largest_ws_shift"], other["largest_shift_tile"]), (0.06, "plain-0-0"))
        bits = 8 * (ps.OVERHEAD + hardening.message_bytes(tiles["plain-0-0"], dark["bits_per_colour_value"]))
        self.assertAlmostEqual(other["changes_per_hidden_bit"], round(100 / (2 * bits), 4))
        self.assertTrue(any(r["tiles"].startswith("dark: tiles") for r in table))   # one row per photo with black areas

    def test_the_leak_sits_in_the_tiles_ws_can_barely_read(self):
        tiles = saturated_tiles()
        self.assertEqual(len(tiles), 17)
        barely = {n for n, p in tiles.items() if ps.ws_readable_share(p) < 0.05}
        self.assertEqual(barely, {"retina-0-0", "retina-10-10"})
        at_edge, changed_count, shift = {}, {}, {}
        for method in (ps.SAFE, ps.NO_FORCED):
            rng = np.random.default_rng(10)
            at_edge[method] = changed_count[method] = 0
            shift[method] = {}
            for name, tile in tiles.items():
                stego = ps.make_stego(method, tile, 0.05, rng)
                changed = ps.values(stego) != ps.values(tile)
                at_edge[method] += int((changed & np.isin(ps.values(tile), (0, 255))).sum())
                changed_count[method] += int(changed.sum())
                shift[method][name] = ws_estimate(stego) - ws_estimate(tile)
        share = {m: at_edge[m] / changed_count[m] for m in at_edge}
        self.assertGreater(share[ps.SAFE], 0.1)                     # safe ±1: many changes are 0 -> 1 or 255 -> 254
        self.assertLess(share[ps.NO_FORCED], share[ps.SAFE] / 3)
        self.assertEqual({n for n, s in shift[ps.SAFE].items() if s > 0.1}, barely)   # the leak: those two tiles only
        self.assertLess(abs(statistics.median(shift[ps.SAFE].values())), 0.02)
        self.assertLess(shift[ps.NO_FORCED]["retina-10-10"], ps.LEAK)               # the fix removes one leak ...
        self.assertGreater(shift[ps.NO_FORCED]["retina-0-0"], 0.1)                  # ... but not the darkest tile's


class NoForcedFlipsTests(unittest.TestCase):
    def test_each_change_has_three_pairs_that_hide_the_same_bits(self):
        for t, pairs in ps.PAIRS.items():
            with self.subTest(change=t):
                self.assertEqual(len(pairs), 3)
                self.assertTrue(all(a ^ b == t for a, b in pairs))
                self.assertEqual(sorted(p for pair in pairs for p in pair), [p for p in range(1, 8) if p != t])

    def test_member_1s_unchanged_reader_gets_the_message_back(self):
        cover = to_bytes(common.Image.fromarray(darkest_tile()))
        for password in (None, "pw-pooled"):
            with self.subTest(password=password):
                log = []
                with ps.no_forced_flips(np.random.default_rng(9), log):
                    stego = image_stego.embed(cover, "meet at the gate", password=password).image
                self.assertEqual(image_stego.extract(stego, password=password), b"meet at the gate")
                self.assertGreater(sum(e["moved_to_a_pair"] for e in log), 0)

    def test_a_group_of_only_black_values_keeps_its_flip(self):
        # The limit of the fix: where every pair of a group holds a 0, no pair is left, so the flip stays.
        log = []
        with ps.fixed_salts(np.random.default_rng(14)), ps.no_forced_flips(np.random.default_rng(15), log):
            hardening.embed_pixels(darkest_tile(), bytes(hardening.message_bytes(darkest_tile(), 0.05)))
        forced, moved = sum(e["forced_to_flip"] for e in log), sum(e["moved_to_a_pair"] for e in log)
        self.assertGreater(moved, 0)
        self.assertGreater(forced, moved)

    def test_member_1s_code_is_put_back(self):
        before = dict(image_stego._Spatial.__dict__)
        with self.assertRaises(RuntimeError), ps.no_forced_flips(np.random.default_rng(11)):
            self.assertIsNot(image_stego._Spatial.write, before["write"])
            raise RuntimeError("stop in the middle")
        self.assertEqual(dict(image_stego._Spatial.__dict__), before)
        self.assertIs(image_stego._Spatial.write, hardening._WRITE)

    def test_fixed_salts_make_the_same_picture_again(self):
        tile = tiles_128()["coffee-0-0"]
        first = ps.make_stego(ps.FLIPS, tile, 0.05, np.random.default_rng(12))
        again = ps.make_stego(ps.FLIPS, tile, 0.05, np.random.default_rng(12))
        other = ps.make_stego(ps.FLIPS, tile, 0.05, np.random.default_rng(13))
        np.testing.assert_array_equal(first, again)
        self.assertFalse(np.array_equal(first, other))

    def test_a_message_that_does_not_fit_is_not_retried(self):
        tile = np.random.default_rng(25).integers(0, 256, (16, 16, 3), dtype=np.uint8)
        for method in (ps.FLIPS, ps.SAFE, ps.NO_FORCED):
            refused = []
            with self.subTest(method=method), self.assertRaises(image_stego.CapacityError):
                ps.make_stego(method, tile, 0.02, np.random.default_rng(26), refused)
            self.assertEqual(refused, [])                          # only a failed extraction check is made again
        with self.assertRaises(ValueError):
            ps.random_lsb(tile, tile.size + 1, np.random.default_rng(27))


if __name__ == "__main__":
    unittest.main()
