"""Automated tests for srm_steganalysis.py: the rich-model (SRM-lite) detector and the benchmark.

A wrong feature or a leaky benchmark would make the comparison meaningless, so each part is
checked on cases with a known answer: the symmetrisation (169 and 325 groups, each closed under
the symmetries of the paper); the rounding of the residuals; the whole 4,290-number feature vector
against a slow position-by-position version written straight from the definitions; pictures worked
out by hand (a flat picture, a linear ramp); the symmetries the features must have (the negative
picture and the turned picture give the same numbers); the stego tiles, which must be exactly
those of ml_steganalysis.build_data; the cross-validation, by recording every training set (no
detector, and no threshold, ever uses a test photo); a detector that learns nothing, which must
give the same thresholds as a fixed one; a score whose scale changes with the training size (as a
Fisher discriminant's does), whose threshold must come from the final model's own training scores;
pure noise, where a leak would show as detection; the "best classic detector", which must be
chosen on the training photos; the measures, the chance P_E, the run summary and the verdicts on
made-up scores with a known answer; and a small end-to-end run, which also checks that the WS row
really is WS and that each ensemble gets its own number of features per learner.

Run from the "Member 5" folder:
    python -m unittest tests.test_srm_steganalysis -v
"""
from __future__ import annotations

import itertools
import math
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

import common  # noqa: E402  (puts Member 1, 2 and 3 on the path)
import ml_steganalysis as ml  # noqa: E402
import srm_steganalysis as srm  # noqa: E402

try:
    import skimage.data  # noqa: F401
except ImportError:
    raise unittest.SkipTest("scikit-image is not installed (pip install -r requirements.txt)")

import fusion_steganalysis  # noqa: E402

TILES = ml.experiment_tiles()

# ------------------------------------------------------------- reference version

SQUARE = {(-1, -1): -1, (-1, 0): 2, (-1, 1): -1, (0, -1): 2, (0, 0): -4, (0, 1): 2, (1, -1): -1, (1, 0): 2, (1, 1): -1}
KERNELS = {
    "1st": ({(0, 1): 1, (0, 0): -1}, {(1, 0): 1, (0, 0): -1}),
    "2nd": ({(0, -1): 1, (0, 1): 1, (0, 0): -2}, {(-1, 0): 1, (1, 0): 1, (0, 0): -2}),
    "3rd": ({(0, -1): 1, (0, 0): -3, (0, 1): 3, (0, 2): -1}, {(-1, 0): 1, (0, 0): -3, (1, 0): 3, (2, 0): -1}),
    "square": (SQUARE,),
    "edge": ({k: v for k, v in SQUARE.items() if k[0] <= 0}, {k: v for k, v in SQUARE.items() if k[0] >= 0},
             {k: v for k, v in SQUARE.items() if k[1] <= 0}, {k: v for k, v in SQUARE.items() if k[1] >= 0}),
}
ROWS, COLUMNS = (0, 1), (1, 0)
ALL = list(itertools.product(range(-2, 3), repeat=4))


def reference_round(r: float, q: int) -> int:
    """r / q rounded with halves away from zero, cut to -2..2."""
    n = min(math.floor(abs(r) / q + 0.5), 2)
    return int(math.copysign(n, r)) if n else 0


def reference_residual(channel: np.ndarray, kernel: dict) -> dict:
    height, width = channel.shape
    return {(i, j): sum(c * int(channel[i + di, j + dj]) for (di, dj), c in kernel.items())
            for i in range(2, height - 2) for j in range(2, width - 2)}


def reference_counts(values: dict, step: tuple[int, int]) -> Counter:
    """How often each (r(p), r(p + step), r(p + 2 step), r(p + 3 step)) occurs."""
    counts = Counter()
    for (i, j) in values:
        points = [(i + k * step[0], j + k * step[1]) for k in range(4)]
        if all(p in values for p in points):
            counts[tuple(values[p] for p in points)] += 1
    return counts


def reference_symmetrised(counts: Counter, sign: bool) -> list[float]:
    """Probabilities added up over each group {d, reverse} (and, with sign, the negatives),
    groups in the order of their smallest member."""
    total = sum(counts.values())

    def key(t):
        group = [t, t[::-1]] + ([tuple(-v for v in t), tuple(-v for v in t[::-1])] if sign else [])
        return min(group)

    keys = sorted({key(t) for t in ALL})
    out = dict.fromkeys(keys, 0.0)
    for t, n in counts.items():
        out[key(t)] += n / total
    return [out[k] for k in keys]


def reference_channel(channel: np.ndarray) -> np.ndarray:
    """The SRM-lite features of one channel, one position at a time, from the definitions."""
    out = []
    for m in (1, 2):
        for _, family, c, kind in srm.SUBMODELS:
            q = c * m
            raw = [reference_residual(channel, k) for k in KERNELS[family]]
            if kind == srm.SPAM:
                quantised = [{p: reference_round(v, q) for p, v in r.items()} for r in raw]
                if family == "square":
                    counts = reference_counts(quantised[0], ROWS) + reference_counts(quantised[0], COLUMNS)
                elif family == "edge":
                    counts = (reference_counts(quantised[0], ROWS) + reference_counts(quantised[1], ROWS)
                              + reference_counts(quantised[2], COLUMNS) + reference_counts(quantised[3], COLUMNS))
                else:
                    counts = reference_counts(quantised[0], ROWS) + reference_counts(quantised[1], COLUMNS)
                out += reference_symmetrised(counts, sign=True)
            else:
                low = {p: reference_round(min(r[p] for r in raw), q) for p in raw[0]}
                high = {p: reference_round(max(r[p] for r in raw), q) for p in raw[0]}
                counts = reference_counts(low, ROWS) + reference_counts(low, COLUMNS)
                for t, n in (reference_counts(high, ROWS) + reference_counts(high, COLUMNS)).items():
                    counts[tuple(-v for v in t)] += n                  # C_min(d) + C_max(-d)
                out += reference_symmetrised(counts, sign=False)
    return np.array(out)


def colour(channel: np.ndarray) -> np.ndarray:
    return np.stack([channel] * 3, axis=-1)


# ======================================================================== features

class SymmetryTests(unittest.TestCase):
    def test_group_counts_and_feature_count(self):
        self.assertEqual(srm.SIGN_AND_DIRECTION.shape, (625, 169))
        self.assertEqual(srm.DIRECTION.shape, (625, 325))
        for matrix in (srm.SIGN_AND_DIRECTION, srm.DIRECTION):
            np.testing.assert_array_equal(matrix.sum(axis=1), 1)          # every combination in exactly one group
        self.assertEqual(srm.FEATURES, 4290)
        table = srm.submodel_table()
        self.assertEqual(table[-1]["features"], 4290)
        self.assertEqual(sum(r["features"] for r in table[:-1]), 4290)
        self.assertEqual(len(table) - 1, 18)                               # 9 submodels x 2 quantisation steps
        self.assertEqual([r["q"] for r in table[:9]], [1, 1, 2, 2, 3, 3, 4, 4, 4])

    def test_groups_are_closed_under_the_symmetries(self):
        code = lambda t: srm._code(np.array(t) + 2)                     # noqa: E731
        column = lambda matrix, t: int(np.argmax(matrix[code(t)]))      # noqa: E731
        t = (-2, 0, 1, 2)
        negative, reverse = tuple(-v for v in t), t[::-1]
        both = tuple(-v for v in reverse)
        self.assertEqual({column(srm.SIGN_AND_DIRECTION, u) for u in (t, negative, reverse, both)},
                         {column(srm.SIGN_AND_DIRECTION, t)})
        self.assertEqual(column(srm.DIRECTION, t), column(srm.DIRECTION, reverse))
        self.assertNotEqual(column(srm.DIRECTION, t), column(srm.DIRECTION, negative))   # minmax keeps the sign
        np.testing.assert_array_equal(srm.NEGATIVE[srm.NEGATIVE], np.arange(625))


class FeatureTests(unittest.TestCase):
    def test_rounding_halves_away_from_zero_and_cut_at_2(self):
        r = np.array([-5, -3, -1, 0, 1, 2, 3, 5])
        np.testing.assert_array_equal(srm.quantise(r, 1) - 2, [-2, -2, -1, 0, 1, 2, 2, 2])
        np.testing.assert_array_equal(srm.quantise(r, 2) - 2, [-2, -2, -1, 0, 1, 1, 2, 2])
        np.testing.assert_array_equal(srm.quantise(np.array([-6, -2, 2, 3, 6]), 4) - 2, [-2, -1, 1, 1, 2])
        np.testing.assert_array_equal(srm.quantise(np.array([1, 2, 3, 9]), 6) - 2, [0, 0, 1, 2])

    def test_matches_a_position_by_position_version(self):
        rng = np.random.default_rng(3)
        channel = rng.integers(90, 111, (9, 11)).astype(np.uint8)         # residuals up to about 80: many cut
        np.testing.assert_allclose(srm.srm_features(channel), reference_channel(channel), atol=1e-12)
        picture = rng.integers(0, 256, (10, 9, 3)).astype(np.uint8)
        picture[:, :, 2] //= 8                                              # three different channels
        expected = np.mean([reference_channel(picture[:, :, c]) for c in range(3)], axis=0)
        np.testing.assert_allclose(srm.srm_features(picture), expected, atol=1e-12)

    def test_flat_picture_has_everything_at_zero(self):
        features = srm.srm_features(np.full((20, 20, 3), 77, np.uint8))
        self.assertEqual(features.shape, (4290,))
        self.assertEqual(int((features == 1).sum()), 18)                   # one 1 per submodel ...
        self.assertEqual(float(features.sum()), 18.0)                      # ... and 0 everywhere else
        start = 0
        for row in srm.submodel_table()[:-1]:                              # the 1 is the group of (0, 0, 0, 0)
            matrix = srm.SIGN_AND_DIRECTION if row["kind"] == srm.SPAM else srm.DIRECTION
            self.assertEqual(features[start + int(np.argmax(matrix[312]))], 1.0)
            start += row["features"]

    def test_linear_ramp(self):
        i, j = np.indices((14, 14))
        features = srm.srm_features((3 * j + 5 * i).astype(np.uint8))      # residuals: 3 along rows, 5 down columns
        table = srm.submodel_table()
        part = {(r["submodel"], r["q"]): features[r["first_feature"]:r["first_feature"] + r["features"]]
                for r in table[:-1]}
        # 1st order: 3 and 5 both cut to 2 (q = 1) or rounded to 2 and 3 -> 2 (q = 2): all (2, 2, 2, 2),
        # in the group of (-2, -2, -2, -2), the first column.
        for q in (1, 2):
            self.assertEqual(part["1st order spam", q][0], 1.0)
            # minmax: min = 3 and max = 5, both 2 after rounding; min gives (2,2,2,2), max gives -(2,2,2,2):
            # half of the mass in each of the first and last groups.
            np.testing.assert_allclose(part["1st order minmax", q][[0, -1]], [0.5, 0.5])
        zero = int(np.argmax(srm.SIGN_AND_DIRECTION[312]))                 # the group of (0, 0, 0, 0)
        for name, q in (("2nd order spam", 2), ("3rd order spam", 3), ("SQUARE 3x3 spam", 4), ("EDGE 3x3 spam", 4)):
            self.assertEqual(part[name, q][zero], 1.0)                      # these kernels see 0 on a ramp

    def test_negative_and_turned_pictures_give_the_same_features(self):
        for name in ("astronaut-0-0", "moon-0-0"):
            tile = TILES[name]
            features = srm.srm_features(tile)
            np.testing.assert_allclose(srm.srm_features(255 - tile), features, atol=1e-12)
            np.testing.assert_allclose(srm.srm_features(tile.transpose(1, 0, 2)), features, atol=1e-12)
        grey = TILES["moon-0-0"]
        np.testing.assert_array_equal(srm.srm_features(grey), srm.srm_features(grey[:, :, 0]))
        each = srm.srm_features(TILES["astronaut-0-0"]).reshape(-1)
        start = 0
        for row in srm.submodel_table()[:-1]:                              # every submodel sums to 1
            self.assertAlmostEqual(float(each[start:start + row["features"]].sum()), 1.0, places=12)
            start += row["features"]

    def test_noise_moves_the_zero_group(self):
        moon = TILES["moon-0-0"][:, :, 0]
        rng = np.random.default_rng(1)
        noisy = np.clip(moon.astype(int) + rng.choice([-1, 0, 1], moon.shape), 0, 255).astype(np.uint8)
        zero = int(np.argmax(srm.SIGN_AND_DIRECTION[312]))
        self.assertLess(srm.srm_features(noisy)[zero], srm.srm_features(moon)[zero] - 0.02)

    def test_too_small(self):
        with self.assertRaises(ValueError):
            srm.srm_features(np.zeros((7, 30), np.uint8))


# ======================================================================= benchmark

def noise_bench(seed, photos=15, per_photo=6, features=40):
    """Made-up features without any signal; column 0 of every row holds the tile number."""
    rng = np.random.default_rng(seed)
    n = photos * per_photo
    clean, stego = rng.normal(size=(n, features)), rng.normal(size=(n, features))
    clean[:, 0] = stego[:, 0] = np.arange(n)
    return clean, stego, ml.photo_folds([f"photo{t // per_photo:02d}" for t in range(n)])


class PictureTests(unittest.TestCase):
    def test_same_stego_tiles_as_ml_steganalysis(self):
        tiles = {n: TILES[n] for n in ("astronaut-0-0", "moon-0-0", "coins-0-0")}
        first, second = np.random.default_rng(5), np.random.default_rng(5)
        reference = ml.build_data(tiles, first, rates=(0.2,))
        bench = srm.build_bench(tiles, second, rates=(0.2,))
        for method in ml.METHODS:
            np.testing.assert_array_equal(bench.stego["spam", method, 0.2], reference.stego[method, 0.2])
            np.testing.assert_array_equal(bench.stego["classic", method, 0.2][:, 3], reference.stego_ws[method, 0.2])
        np.testing.assert_array_equal(bench.clean["spam"], reference.clean)
        self.assertEqual(first.random(), second.random())                 # the generator was used the same way
        self.assertEqual(bench.photos, reference.photos)
        self.assertEqual(fusion_steganalysis.DETECTORS[3], "WS")


class CrossValidationTests(unittest.TestCase):
    def test_no_detector_and_no_threshold_uses_a_test_photo(self):
        clean, stego, folds = noise_bench(1)
        trained = []

        def fit(c, s):
            trained.append(set(c[:, 0].astype(int)))
            np.testing.assert_array_equal(c[:, 0], s[:, 0])               # a tile and its stego version together
            return lambda x: x[:, 1]                                        # learns nothing: a fixed score

        scores = srm.learned(fit, clean, stego, folds)
        self.assertEqual(len(trained), 15)                                  # 10 inner pairs + 5 outer
        fold_of = dict(enumerate(folds))
        missing = sorted(len({fold_of[t] for t in range(len(folds))} - {fold_of[t] for t in s}) for s in trained)
        self.assertEqual(missing, [1] * 5 + [2] * 10)
        same = srm.fixed(clean[:, 1], stego[:, 1], folds)                   # so thresholds = the fixed detector's
        np.testing.assert_array_equal(scores.thresholds, same.thresholds)
        np.testing.assert_array_equal(scores.clean, same.clean)
        for f in range(5):                                                  # and they come from the training photos
            self.assertEqual(same.thresholds[f], ml.alarm_threshold(clean[folds != f, 1]))

    def test_threshold_of_a_score_without_a_fixed_scale(self):
        clean, stego, folds = noise_bench(9)
        sizes = []

        def fit(c, s):                                                      # the scale shrinks as 1 / rows, like
            sizes.append(len(c))                                            # fusion_steganalysis.FisherDiscriminant
            return lambda x, n=len(c): x[:, 1] / n

        scores = srm.learned(fit, clean, stego, folds, inner=False)
        self.assertEqual(len(sizes), 5)                                     # no inner models
        for f in range(5):
            train = folds != f
            self.assertEqual(scores.thresholds[f], ml.alarm_threshold(clean[train, 1] / train.sum()))
        found = srm.measures(scores, folds)
        self.assertGreater(found["false_alarms_5pct"], 0.0)                 # about 5% on new tiles
        self.assertLess(found["false_alarms_5pct"], 0.12)

    def test_pure_noise_is_not_detected(self):
        clean, stego, folds = noise_bench(2)
        rng = np.random.default_rng(3)
        found = srm.measures(srm.learned(srm._ensemble(rng, 15), clean[:, 1:], stego[:, 1:], folds), folds)
        self.assertGreater(found["auc"], 0.35)
        self.assertLess(found["auc"], 0.65)
        self.assertLess(found["false_alarms_5pct"], 0.15)
        self.assertLess(found["caught_5pct"], 0.2)
        chance = srm.chance_p_e(srm.fixed(clean[:, 1], stego[:, 1], folds), folds, rng, swaps=300)
        self.assertGreater(chance, 0.35)
        self.assertLess(chance, 0.5)

    def test_separable_data_is_caught(self):
        clean, stego, folds = noise_bench(4)
        stego[:, 1:6] += 4.0
        for fit in (srm._ensemble(np.random.default_rng(5), 10), srm._fusion):
            found = srm.measures(srm.learned(fit, clean[:, 1:12], stego[:, 1:12], folds), folds)
            self.assertEqual(found["auc"], 1.0)
            self.assertEqual(found["p_e"], 0.0)
            self.assertEqual(found["caught_5pct"], 1.0)
            # Vote shares are coarse: when 95% of the inner clean scores are 0 votes, the threshold is 0 and
            # a clean test tile with a single vote is flagged, so false alarms can exceed 5% a little.
            self.assertLessEqual(found["false_alarms_5pct"], 0.2)

    def test_best_classic_is_chosen_on_the_training_photos(self):
        rng = np.random.default_rng(6)
        clean, stego, folds = noise_bench(6, features=7)
        clean, stego = rng.normal(size=clean.shape), rng.normal(size=stego.shape)
        stego[folds == 0, 2] += 10                                          # perfect, but only in fold 0
        stego[:, 5] += 1.0                                                  # good everywhere
        scores = srm.best_classic(clean, stego, folds)
        self.assertEqual(scores.picked, [fusion_steganalysis.DETECTORS[5]] * 5)
        test = folds == 0
        np.testing.assert_array_equal(scores.stego[test], stego[test, 5])  # not the column that is perfect there
        self.assertEqual(scores.thresholds[0], ml.alarm_threshold(clean[~test, 5]))

    def test_measures_known_answers(self):
        folds = np.repeat(np.arange(5), 4)
        scores = srm.Scores(np.zeros(20), np.ones(20), np.full(5, 0.5))
        self.assertEqual(srm.measures(scores, folds), {"auc": 1.0, "p_e": 0.0, "caught_5pct": 1.0,
                                                       "false_alarms_5pct": 0.0, "caught_5pct_test_threshold": 1.0})
        scores = srm.Scores(np.zeros(20), np.zeros(20), np.full(5, -1.0))  # no signal, threshold below everything
        found = srm.measures(scores, folds)
        self.assertEqual((found["auc"], found["caught_5pct"], found["false_alarms_5pct"]), (0.5, 1.0, 1.0))
        scores = srm.Scores(np.zeros(20), np.full(20, 0.5), np.full(5, 0.5))  # "stego" only ABOVE the threshold
        self.assertEqual(srm.measures(scores, folds)["caught_5pct"], 0.0)

    def test_chance_p_e_of_perfect_scores(self):
        folds = np.repeat(np.arange(5), 18)
        rng = np.random.default_rng(10)
        scores = srm.Scores(rng.random(90) * 0.5, 1 + rng.random(90) * 0.5, np.zeros(5))
        self.assertEqual(srm.measures(scores, folds)["p_e"], 0.0)
        chance = srm.chance_p_e(scores, folds, rng, swaps=400)             # swapping the pairs removes the signal
        self.assertGreater(chance, 0.35)
        self.assertLess(chance, 0.5)


def made_up_runs(seed: int, combos: dict, photos: int = 15, per_photo: int = 6):
    """Scores of every detector for each (rate, method) of combos: rate -> True when SRM-lite is
    perfect and the rivals have no signal, False for the other way round."""
    rng = np.random.default_rng(seed)
    n = photos * per_photo
    names = [f"photo{t // per_photo:02d}" for t in range(n)]
    folds = ml.photo_folds(names)
    found, rows = {}, []
    for rate, srm_wins in combos.items():
        for detector in srm.DETECTORS:
            perfect = (detector == srm.SRM) == srm_wins
            clean, stego = rng.normal(size=n), rng.normal(size=n) + (10 if perfect else 0)
            found[rate, ml.TEAM_SAFE, detector] = srm.Scores(clean, stego, np.zeros(5))
            rows.append({"bits_per_colour_value": rate, "method": ml.TEAM_SAFE, "detector": detector,
                         **srm.measures(found[rate, ml.TEAM_SAFE, detector], folds)})
    return rows, found, names


class SummaryTests(unittest.TestCase):
    def test_run_summary(self):
        runs = [made_up_runs(seed, {0.2: True})[0] for seed in (1, 2, 3)]
        for run, auc in zip(runs, (0.6, 0.8, 0.7)):
            run[0]["auc"] = auc
        summary = srm.run_summary(runs, {(0.2, ml.TEAM_SAFE): ["WS", "SPA", "WS", "SPA", "RS analysis"]})
        first = summary[0]
        self.assertEqual(first["detector"], srm.SRM)
        self.assertAlmostEqual(first["auc"], 0.7)
        self.assertEqual((first["auc_low"], first["auc_high"], first["runs"]), (0.6, 0.8, 3))
        self.assertEqual(first["auc_each_run"], "0.600 0.800 0.700")
        for row in summary:
            for key in ("auc", "p_e", "caught_5pct", "false_alarms_5pct"):
                self.assertLessEqual(row[key + "_low"], row[key])
                self.assertLessEqual(row[key], row[key + "_high"])
        best = next(r for r in summary if r["detector"] == srm.BEST)
        self.assertEqual(best["picked_in_folds"], "SPA 2, WS 2, RS analysis 1")    # ties in name order

    def test_verdict(self):
        up, down, mixed = np.array([0.05, 0.1]), np.array([-0.05, -0.1]), np.array([-0.01, 0.1])
        self.assertEqual(srm.verdict(up, 0.02, 0.2, "SPAM"), "SRM-lite better")
        self.assertEqual(srm.verdict(up, 0.0003, 0.2, "SPAM"), "borderline (SRM-lite ahead in every run)")
        self.assertEqual(srm.verdict(up, -0.003, 0.2, "SPAM"), "borderline (SRM-lite ahead in every run)")
        self.assertEqual(srm.verdict(up, -0.02, 0.2, "SPAM"), "no clear difference")
        self.assertEqual(srm.verdict(mixed, 0.02, 0.2, "SPAM"), "no clear difference")
        self.assertEqual(srm.verdict(down, -0.2, -0.02, "WS"), "WS better")
        self.assertEqual(srm.verdict(down, -0.2, 0.001, "WS"), "borderline (WS ahead in every run)")
        self.assertEqual(srm.verdict(down, -0.2, 0.3, "WS"), "no clear difference")

    def test_weighted_aucs_match_ml_steganalysis(self):
        rng = np.random.default_rng(11)
        clean, stego = rng.normal(size=60), rng.normal(size=60) + 0.5
        clean[:5] = stego[:5]                                                  # some ties, which count half
        weights = ml._photo_weights([f"photo{t // 6}" for t in range(60)], rng, 300)
        np.testing.assert_allclose(srm.weighted_aucs(clean, stego, weights),
                                   ml._weighted_aucs(clean, stego, weights), atol=1e-12)
        self.assertAlmostEqual(float(srm.weighted_aucs(clean, stego, np.ones((1, 60)))[0]), ml._auc(clean, stego))

    def test_comparison_known_answers(self):
        runs, found, names = zip(*(made_up_runs(seed, {0.1: True, 0.2: False}) for seed in (4, 5)))
        summary = srm.run_summary(list(runs), {(r, ml.TEAM_SAFE): ["WS"] for r in (0.1, 0.2)})
        table = srm.comparison(summary, list(runs), found[0], names[0], np.random.default_rng(6), draws=200)
        wins, losses = table
        self.assertEqual((wins["bits_per_colour_value"], losses["bits_per_colour_value"]), (0.1, 0.2))
        for _, label, rival in srm.RIVALS:
            self.assertEqual(wins[f"srm_vs_{label}"], "SRM-lite better")
            self.assertEqual(losses[f"srm_vs_{label}"], f"{rival} better")
            self.assertGreater(wins[f"srm_minus_{label}"], 0.3)                    # SRM-lite minus the rival
            self.assertGreater(wins[f"srm_minus_{label}_bootstrap_low"], 0.3)
            self.assertLess(losses[f"srm_minus_{label}_bootstrap_high"], -0.3)
            self.assertLessEqual(wins[f"srm_minus_{label}_low_run"], wins[f"srm_minus_{label}_high_run"])
        self.assertEqual(wins["srm_auc"], 1.0)
        self.assertEqual(losses["ws_auc"], 1.0)


class EndToEndTests(unittest.TestCase):
    def test_small_benchmark_and_chart(self):
        tiles = ml.experiment_tiles(limit=2)
        rng = np.random.default_rng(7)
        bench = srm.build_bench(tiles, rng, rates=(0.2,), methods=(ml.RANDOM_LSB, ml.TEAM_SAFE))
        self.assertEqual(bench.clean["srm"].shape, (len(tiles), 4290))
        trained, original = [], ml.train_ensemble

        def recorder(clean, stego, **options):
            trained.append((clean.shape[1], options["d_sub"]))
            return original(clean, stego, **options)

        with mock.patch.object(ml, "train_ensemble", side_effect=recorder):
            rows, found = srm.evaluate(bench, rng)
        self.assertEqual(set(trained), {(4290, srm.SRM_SUBSPACE), (686, ml.SUBSPACE)})
        self.assertEqual(len(rows), 2 * len(srm.DETECTORS))
        for row in rows:
            for key in ("auc", "p_e", "caught_5pct", "false_alarms_5pct"):
                self.assertTrue(0 <= row[key] <= 1, (row, key))
        folds = ml.photo_folds(bench.photos)
        clean, stego = bench.clean["classic"], bench.stego["classic", ml.RANDOM_LSB, 0.2]
        ws = next(r for r in rows if r["method"] == ml.RANDOM_LSB and r["detector"] == srm.WS)
        self.assertAlmostEqual(ws["auc"], np.mean([ml._auc(clean[folds == f, 3], stego[folds == f, 3])
                                                   for f in range(5)]))   # column 3 of the classic scores is WS
        self.assertGreater(ws["auc"], 0.75)                                 # 0.2 bits per value of plain LSB
        fusion = found[0.2, ml.RANDOM_LSB, srm.FUSION]                      # threshold from its own training scores
        train = folds != 0
        model = fusion_steganalysis.FisherDiscriminant().fit(clean[train], stego[train])
        self.assertEqual(fusion.thresholds[0], ml.alarm_threshold(model.score(clean[train])))
        summary = srm.run_summary([rows], {key[:2]: s.picked for key, s in found.items() if key[2] == srm.BEST})
        table = srm.comparison(summary, [rows], found, bench.photos, np.random.default_rng(8), draws=50)
        self.assertEqual(len(table), 2)
        for _, label, rival in srm.RIVALS:
            self.assertIn(table[0][f"srm_vs_{label}"], ("SRM-lite better", f"{rival} better", "no clear difference",
                                                        "borderline (SRM-lite ahead in every run)",
                                                        f"borderline ({rival} ahead in every run)"))
        full = [dict(r, bits_per_colour_value=0.2, method=m, auc_low=r["auc"], auc_high=r["auc"])
                for m in ml.METHODS for r in summary[:len(srm.DETECTORS)]]
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(common, "RESULTS", Path(folder)):
            self.assertTrue(srm.chart(full).exists())


if __name__ == "__main__":
    unittest.main()
