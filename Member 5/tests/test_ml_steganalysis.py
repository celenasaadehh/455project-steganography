"""Automated tests for ml_steganalysis.py: the machine-learning (blind) detector.

A wrong feature or a leaky test would make the machine-learning results meaningless, so each
part is checked on cases with a known answer: the SPAM features against a slow loop-by-loop
version written straight from the paper's definitions and against pictures worked out by hand
(a flat picture, a ramp, a steep ramp that has to be cut to -3..+3); the FLD ensemble on data
that can and cannot be separated, and each learner's cut-off on classes of different sizes; the
metrics (P_E, the chance level a guessing detector gets, the share of stego tiles above their
own clean tile); the cross-validation, by recording every training set and every scored tile
(no model ever scores a photo it was trained on) and on pure noise, where a leak would show as
perfect detection; the per-photo table (one threshold for all photos); LSB matching; the
header the team's method adds; the tiling, save and load of the detector and its verdict; and,
end to end, that the detector catches heavy ±1 noise in typical photos it has never seen,
where the classic WS detector is blind.

Run from the "Member 5" folder:
    python -m unittest tests.test_ml_steganalysis -v
"""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

import common  # noqa: E402  (puts Member 1, 2 and 3 on the path)
import ml_steganalysis as ml  # noqa: E402

try:
    import skimage.data  # noqa: F401
except ImportError:
    raise unittest.SkipTest("scikit-image is not installed (pip install -r requirements.txt)")

import hardening  # noqa: E402
import steganalysis  # noqa: E402
from detect import ws_estimate  # noqa: E402

TILES = ml.experiment_tiles()
FLAT_FLAT_FLAT = 3 * 49 + 3 * 7 + 3            # index of P(next 0 | previous 0, 0)


def reference_spam(channel: np.ndarray, joint: bool = False) -> np.ndarray:
    """SPAM written straight from Pevny, Bas and Fridrich (2010), one pixel at a time: for each
    direction d, D(p) = I(p) - I(p + d) cut to -3..3, and M[u, v, w] = P(D(p + 2d) = w | D(p) = u,
    D(p + d) = v); then the average of the 4 straight and of the 4 diagonal directions.
    joint=True divides the counts by their total instead (P(u, v, w))."""
    values = channel.astype(int)
    height, width = values.shape
    groups = (((0, 1), (0, -1), (1, 0), (-1, 0)), ((1, 1), (-1, -1), (1, -1), (-1, 1)))
    out = []
    for directions in groups:
        matrices = []
        for dy, dx in directions:
            counts = np.zeros((7, 7, 7))
            for i in range(height):
                for j in range(width):
                    points = [(i + k * dy, j + k * dx) for k in range(4)]
                    if all(0 <= y < height and 0 <= x < width for y, x in points):
                        d = [int(np.clip(values[points[k]] - values[points[k + 1]], -3, 3)) + 3 for k in range(3)]
                        counts[d[0], d[1], d[2]] += 1
            totals = counts.sum() if joint else counts.sum(axis=2, keepdims=True)
            matrices.append(np.divide(counts, totals, out=np.zeros_like(counts), where=totals > 0).reshape(-1))
        out.append(np.mean(matrices, axis=0))
    return np.concatenate(out)


def colour(channel: np.ndarray) -> np.ndarray:
    return np.stack([channel] * 3, axis=-1)


def synthetic(rng, n, shift):
    """n clean feature vectors and n stego ones that differ by `shift` in the first 20 features."""
    clean = rng.normal(size=(n, ml.FEATURES))
    stego = rng.normal(size=(n, ml.FEATURES))
    stego[:, :20] += shift
    return clean, stego


def noise_data(seed, photos=15, per_photo=6, features=300, keys=((ml.TEAM_FLIPS, 0.2),)) -> ml.Data:
    """Made-up Data in which clean and stego tiles are pure noise (no signal at all). Column 0 of every
    feature row holds the tile number, so a recorder can tell which tiles a model saw."""
    rng = np.random.default_rng(seed)
    n = photos * per_photo
    names = [f"photo{p:02d}-{t}" for p in range(photos) for t in range(per_photo)]
    clean = rng.normal(size=(n, features))
    clean[:, 0] = np.arange(n)
    stego = {}
    for key in keys:
        stego[key] = rng.normal(size=(n, features))
        stego[key][:, 0] = clean[:, 0]
    return ml.Data(names, [name.split("-")[0] for name in names], np.zeros(n, bool), clean, rng.random(n), stego,
                   {key: rng.random(n) for key in keys})


class SpamFeatureTests(unittest.TestCase):
    def test_matches_a_loop_by_loop_version_of_the_paper(self):
        rng = np.random.default_rng(1)
        channel = rng.integers(100, 109, (11, 13)).astype(np.uint8)        # differences from -8 to 8: some are cut
        np.testing.assert_allclose(ml.spam_features(channel), reference_spam(channel), atol=1e-12)
        np.testing.assert_allclose(ml.spam_features(channel, joint=True), reference_spam(channel, joint=True),
                                   atol=1e-12)
        picture = rng.integers(0, 256, (9, 12, 3)).astype(np.uint8)
        picture[:, :, 1] //= 16                                             # three different channels
        expected = np.mean([reference_spam(picture[:, :, c]) for c in range(3)], axis=0)
        np.testing.assert_allclose(ml.spam_features(picture), expected, atol=1e-12)

    def test_size_and_sums(self):
        features = ml.spam_features(TILES["astronaut-0-0"])
        self.assertEqual(features.shape, (686,))
        self.assertTrue(((features >= 0) & (features <= 1)).all())
        # For each pair of previous differences, P(next | pair) is a probability distribution: it sums to 1
        # where the pair occurs (averaged over directions and channels, it can only be less where it is rare).
        sums = features.reshape(2, 49, 7).sum(axis=2)
        self.assertTrue(np.all(sums <= 1 + 1e-12))
        np.testing.assert_allclose(sums[:, 3 * 7 + 3], 1.0)                 # "flat, flat" occurs everywhere
        self.assertGreater(np.count_nonzero(np.isclose(sums, 1.0)), 60)
        joint = ml.spam_features(TILES["astronaut-0-0"], joint=True)        # joint: each half sums to 1
        np.testing.assert_allclose(joint.reshape(2, 343).sum(axis=1), 1.0)

    def test_flat_picture(self):
        features = ml.spam_features(np.full((32, 32, 3), 90, np.uint8))
        expected = np.zeros(686)
        expected[FLAT_FLAT_FLAT] = expected[343 + FLAT_FLAT_FLAT] = 1.0         # always "flat, flat, flat"
        np.testing.assert_array_equal(features, expected)

    def test_ramp_worked_out_by_hand(self):
        # I(i, j) = j: right gives -1 every time, left +1, down and up 0; every diagonal gives -1 or +1.
        ramp = np.tile(np.arange(32, dtype=np.uint8), (20, 1))
        features = ml.spam_features(ramp)
        minus, plus = 2 * 49 + 2 * 7 + 2, 4 * 49 + 4 * 7 + 4
        expected = np.zeros(686)
        expected[minus], expected[plus], expected[FLAT_FLAT_FLAT] = 0.25, 0.25, 0.5
        expected[343 + minus], expected[343 + plus] = 0.5, 0.5
        np.testing.assert_allclose(features, expected)
        # A steep ramp (steps of 5) is cut to -3..+3.
        steep = np.tile((np.arange(40) * 5).astype(np.uint8), (20, 1))
        features = ml.spam_features(steep)
        self.assertAlmostEqual(features[0], 0.25)                            # (-3, -3, -3)
        self.assertAlmostEqual(features[342], 0.25)                          # (+3, +3, +3)
        self.assertAlmostEqual(features[343 + 0] + features[343 + 342], 1.0)

    def test_turning_or_mirroring_changes_nothing(self):
        tile = TILES["coffee-0-0"]
        reference = ml.spam_features(tile)
        for turns in range(4):
            for mirror in (False, True):
                view = np.rot90(tile, turns)
                view = view[:, ::-1] if mirror else view
                np.testing.assert_allclose(ml.spam_features(np.ascontiguousarray(view)), reference, atol=1e-12)

    def test_black_and_white_uses_one_channel(self):
        grey = TILES["camera-0-0"][:, :, 0]
        np.testing.assert_array_equal(ml.spam_features(colour(grey)), ml.spam_features(grey))
        tile = TILES["astronaut-0-0"]
        rgba = np.dstack([tile, np.full(tile.shape[:2], 255, np.uint8)])
        np.testing.assert_array_equal(ml.spam_features(rgba), ml.spam_features(tile))     # transparency is ignored
        expected = np.mean([ml.spam_features(tile[:, :, c]) for c in range(3)], axis=0)
        np.testing.assert_allclose(ml.spam_features(tile), expected)

    def test_hidden_noise_makes_flat_areas_rarer(self):
        tile = TILES["moon-0-0"]
        noisy = ml.hide(ml.LSB_MATCHING, tile, hardening.message_bytes(tile, 0.5), np.random.default_rng(2))
        self.assertLess(ml.spam_features(noisy)[FLAT_FLAT_FLAT], ml.spam_features(tile)[FLAT_FLAT_FLAT] - 0.02)

    def test_feature_names(self):
        self.assertEqual(ml.feature_name(FLAT_FLAT_FLAT), "straight: P(next 0 | previous 0, 0)")
        self.assertEqual(ml.feature_name(343), "diagonal: P(next -3 | previous -3, -3)")
        self.assertEqual(ml.feature_name(685), "diagonal: P(next +3 | previous +3, +3)")

    def test_too_small(self):
        with self.assertRaises(ValueError):
            ml.spam_features(np.zeros((3, 10), np.uint8))


class MetricTests(unittest.TestCase):
    def test_p_error(self):
        self.assertEqual(ml.p_error([0, 1], [2, 3]), 0.0)
        self.assertEqual(ml.p_error([1, 1], [1, 1]), 0.5)
        self.assertEqual(ml.p_error([0, 2], [1, 3]), 0.25)
        self.assertEqual(ml.p_error([2, 3], [0, 1]), 0.5)            # a detector that is backwards is no better than guessing

    def test_many_at_once_give_the_same_answers(self):
        rng = np.random.default_rng(15)
        clean, stego = rng.integers(0, 8, (40, 30)) / 7, rng.integers(0, 8, (40, 25)) / 7   # many ties
        np.testing.assert_allclose(ml.p_errors(clean, stego), [ml.p_error(c, s) for c, s in zip(clean, stego)])
        np.testing.assert_allclose(ml.aucs(clean, stego), [ml._auc(c, s) for c, s in zip(clean, stego)])

    def test_error_at_a_fixed_cutoff(self):
        self.assertEqual(ml.error_at([0, 1], [2, 3], 1.5), 0.0)
        self.assertEqual(ml.error_at([0, 1], [2, 3], 2.5), 0.25)
        self.assertEqual(ml.error_at([0, 1], [2, 3], 5.0), 0.5)

    def test_above_own_cover(self):
        self.assertEqual(ml.above_own_cover([0.1, 0.5, 0.9], [0.2, 0.5, 0.1]), 0.5)   # wins, tie, loses
        self.assertEqual(ml.above_own_cover([0.9, 0.8], [0.95, 0.85]), 1.0)          # always above its own cover

    def test_alarm_threshold_flags_at_most_5_percent(self):
        clean = np.arange(100) / 100
        threshold = ml.alarm_threshold(clean)
        self.assertAlmostEqual(threshold, 0.94)
        self.assertLessEqual(np.mean(clean > threshold), 0.05)
        self.assertEqual(ml.alarm_threshold(np.zeros(30)), 0.0)

    def test_chance_level_of_a_guessing_detector(self):
        # 90 tiles in 5 folds, scores with no signal at all (vote shares of 51 learners), and a second
        # "detector" that is always right. P_E picks its threshold on the test tiles, so guessing gets
        # clearly less than 0.5; the AUC stays at 0.5. The perfect one is far outside the chance range.
        rng = np.random.default_rng(16)
        data = noise_data(17, photos=15, per_photo=6, features=2, keys=((ml.LSB_MATCHING, 0.2), (ml.TEAM_FLIPS, 0.2)))
        clean = rng.integers(0, 52, 90) / 51
        out_of_fold = {(ml.TEAM_FLIPS, 0.2): (clean, rng.integers(0, 52, 90) / 51),
                       (ml.LSB_MATCHING, 0.2): (clean, clean + 2.0)}
        rows = {r["method"]: r for r in ml.chance_check(data, out_of_fold, np.random.default_rng(18), 500, 500)}
        guess, perfect = rows[ml.TEAM_FLIPS], rows[ml.LSB_MATCHING]
        self.assertTrue(0.40 < guess["chance_p_e"] < 0.48)
        self.assertGreater(guess["p_value_label_swap"], 0.05)
        self.assertLess(guess["pooled_auc_low"], 0.5)
        self.assertGreater(guess["pooled_auc_high"], 0.5)
        self.assertEqual(perfect["ml_auc"], 1.0)
        self.assertEqual(perfect["ml_p_e"], 0.0)
        self.assertAlmostEqual(perfect["p_value_label_swap"], 1 / 501)
        self.assertEqual(perfect["pooled_auc_low"], 1.0)
        self.assertEqual(perfect["above_own_cover"], 1.0)
        self.assertGreater(guess["gap_low"], 0.3)                       # LSB matching minus this, by photo bootstrap
        self.assertEqual(perfect["gap_low"], "")


class EnsembleTests(unittest.TestCase):
    def test_learns_a_problem_that_can_be_learned(self):
        rng = np.random.default_rng(3)
        clean, stego = synthetic(rng, 150, 1.2)
        model = ml.train_ensemble(clean, stego, rng=rng)
        test_clean, test_stego = synthetic(rng, 150, 1.2)
        scores_clean, scores_stego = model.score(test_clean), model.score(test_stego)
        self.assertGreater(ml._auc(scores_clean, scores_stego), 0.95)
        self.assertLess(ml.p_error(scores_clean, scores_stego), 0.1)
        self.assertLess(model.oob_error, 0.15)                              # the free estimate agrees

    def test_learns_nothing_from_noise(self):
        rng = np.random.default_rng(4)
        clean, stego = synthetic(rng, 150, 0.0)
        model = ml.train_ensemble(clean, stego, rng=rng)
        test_clean, test_stego = synthetic(rng, 300, 0.0)
        self.assertAlmostEqual(ml._auc(model.score(test_clean), model.score(test_stego)), 0.5, delta=0.1)
        self.assertGreater(model.oob_error, 0.35)

    def test_each_learner_cuts_between_the_classes(self):
        # One feature: clean values 0..1, stego values 1.2..2.2, three stego versions per clean picture.
        # After standardising, 0 lies at 1.4, inside the stego values, so a learner that kept the cut-off at 0
        # would call 20% of the stego pictures clean. Each learner's own cut-off must fall in the gap.
        clean = np.linspace(0, 1, 60)[:, None]
        stego = np.tile(np.linspace(1.2, 2.2, 60), 3)[:, None]
        model = ml.train_ensemble(clean, stego, np.tile(np.arange(60), 3), np.random.default_rng(19), learners=7)
        np.testing.assert_array_equal(model.score(clean), 0.0)
        np.testing.assert_array_equal(model.score(stego), 1.0)
        projections = model.projections(np.vstack([clean, stego]))
        self.assertTrue(np.all(projections[:60].max(axis=0) < model.thresholds))
        self.assertTrue(np.all(model.thresholds < projections[60:].min(axis=0)))

    def test_votes_and_seed(self):
        rng = np.random.default_rng(5)
        clean, stego = synthetic(rng, 60, 0.5)
        one = ml.train_ensemble(clean, stego, rng=np.random.default_rng(9), learners=11, d_sub=50)
        two = ml.train_ensemble(clean, stego, rng=np.random.default_rng(9), learners=11, d_sub=50)
        np.testing.assert_array_equal(one.weights, two.weights)            # same seed, same detector
        scores = one.score(np.vstack([clean, stego]))
        np.testing.assert_allclose(scores * 11, np.round(scores * 11))     # a share of 11 votes
        self.assertEqual(one.subspaces.shape, (11, 50))
        self.assertTrue(all(len(set(row)) == 50 for row in one.subspaces))  # no feature twice in one learner

    def test_several_stego_versions_per_clean_picture(self):
        rng = np.random.default_rng(6)
        clean, stego = synthetic(rng, 80, 1.0)
        extra = stego + rng.normal(scale=0.1, size=stego.shape)
        model = ml.train_ensemble(clean, np.vstack([stego, extra]), np.tile(np.arange(80), 2), rng=rng)
        test_clean, test_stego = synthetic(rng, 100, 1.0)
        self.assertGreater(ml._auc(model.score(test_clean), model.score(test_stego)), 0.95)

    def test_subspace_is_chosen_by_out_of_bag_error(self):
        rng = np.random.default_rng(7)
        clean, stego = synthetic(rng, 60, 0.6)
        model, table = ml.tuned_ensemble(clean, stego, None, rng, choices=(20, 60))
        self.assertEqual([row["features_per_learner"] for row in table], [20, 60])
        best = min(table, key=lambda row: row["out_of_bag_error"])
        self.assertEqual(model.subspaces.shape[1], best["features_per_learner"])

    def test_subspace_is_chosen_by_cross_validation_by_photo(self):
        rng = np.random.default_rng(8)
        clean, stego = synthetic(rng, 64, 0.6)
        photos = [f"photo{i % 8}" for i in range(64)]
        model, table = ml.tuned_ensemble(clean, stego, None, rng, choices=(20, 60), groups=photos)
        best = max(table, key=lambda row: row["inner_cv_auc"])
        self.assertEqual(model.subspaces.shape[1], best["features_per_learner"])
        self.assertTrue(all(0.5 < row["inner_cv_auc"] <= 1.0 for row in table))     # real signal, real estimate
        with self.assertRaises(ValueError):
            ml.tuned_ensemble(clean, stego, None, rng, choices=(20,), groups=["one photo"] * 64)


class CrossValidationTests(unittest.TestCase):
    def test_no_model_ever_scores_a_photo_it_was_trained_on(self):
        # Every call to train_ensemble and every score is recorded (column 0 of a feature row is its tile).
        # cross_validate: the by-photo detectors never score a photo they saw; the tile-split detectors (the
        # leaky comparison) never score a tile they saw. final_detector, with its inner cross-validation:
        # no detector ever scores a photo it saw. A cover and its stego versions are always trained together.
        trained, scored, keep = {}, [], []
        real_train, real_score = ml.train_ensemble, ml.Ensemble.score

        def recording_train(clean, stego, *args, **kwargs):
            model = real_train(clean, stego, *args, **kwargs)
            keep.append(model)                                               # so that id() is never reused
            trained[id(model)] = set(clean[:, 0].astype(int))
            self.assertLessEqual(set(stego[:, 0].astype(int)), trained[id(model)])
            return model

        def recording_score(model, features):
            scored.append((id(model), set(np.atleast_2d(features)[:, 0].astype(int))))
            return real_score(model, features)

        keys = tuple((method, rate) for method in ml.TEAM for rate in ml.RATES)
        data = noise_data(21, photos=10, per_photo=5, features=40, keys=keys)
        photo = np.array(data.photos)
        every_photo = set(data.photos)
        with mock.patch.object(ml, "train_ensemble", side_effect=recording_train), \
                mock.patch.object(ml.Ensemble, "score", recording_score):
            ml.cross_validate(data, np.random.default_rng(22))
            split = len(scored)
            ml.final_detector(data, np.random.default_rng(23))
        by_photo = tile_split = 0
        for index, (model, tiles) in enumerate(scored):
            seen = trained[model]
            self.assertFalse(tiles & seen)                                   # never a tile it was trained on
            if index < split and set(photo[list(seen)]) == every_photo:
                tile_split += 1                                              # the leaky comparison
            else:
                by_photo += 1
                self.assertFalse(set(photo[list(tiles)]) & set(photo[list(seen)]))   # never a photo it saw
        self.assertEqual(tile_split, 6 * ml.FOLDS * 2)                       # 6 detectors, clean and stego scored
        self.assertGreater(by_photo, 6 * ml.FOLDS * 3)

    def test_pure_noise_gives_guessing(self):
        # Clean and stego tiles are pure noise in 300 dimensions. A detector that has seen the test tiles
        # recognises them (AUC 1.0 on its own training tiles); one tested correctly can only guess.
        data = noise_data(30)
        row = ml.cross_validate(data, np.random.default_rng(1))[0][0]
        self.assertAlmostEqual(row["ml_auc"], 0.5, delta=0.15)
        self.assertAlmostEqual(row["ml_auc_tile_split_leak"], 0.5, delta=0.15)
        model = ml.train_ensemble(data.clean, data.stego[ml.TEAM_FLIPS, 0.2], rng=np.random.default_rng(2))
        self.assertGreater(ml._auc(model.score(data.clean), model.score(data.stego[ml.TEAM_FLIPS, 0.2])), 0.95)

    def test_by_photo_uses_one_threshold_for_all_photos(self):
        # Photo A: every stego tile beats every clean tile (AUC 1.0), but all its scores are low, so with one
        # threshold for both photos (the highest clean score here) none of A's stego tiles is flagged.
        key = (ml.TEAM_FLIPS, 0.2)
        data = ml.Data(["moon-0-0", "moon-0-1", "astronaut-0-0", "astronaut-0-1"], ["moon", "moon", "astronaut",
                       "astronaut"], np.array([True, True, False, False]), np.zeros((4, 3)), np.array([0.0, 0.1, 0.0, 0.1]),
                       {key: np.zeros((4, 3))}, {key: np.array([0.2, 0.3, 0.0, 0.1])})
        out_of_fold = {key: (np.array([0.10, 0.12, 0.80, 0.82]), np.array([0.30, 0.32, 0.90, 0.92]))}
        rows = {r["photo"]: r for r in ml.by_photo(data, out_of_fold)}
        moon, astronaut = rows["moon"], rows["astronaut"]
        self.assertEqual(moon["ml_auc_within_photo"], 1.0)
        self.assertEqual(moon["ml_above_own_cover"], 1.0)
        self.assertEqual(moon["threshold_5pct"], 0.82)
        self.assertEqual(moon["ml_stego_flagged_5pct"], 0.0)
        self.assertEqual(moon["ml_stego_above_half_votes"], 0.0)
        self.assertEqual(astronaut["ml_auc_within_photo"], 1.0)
        self.assertEqual(astronaut["ml_stego_flagged_5pct"], 1.0)
        self.assertEqual(astronaut["ml_clean_above_half_votes"], 1.0)
        self.assertEqual(moon["ws_auc_within_photo"], 1.0)
        self.assertEqual(moon["black_and_white"], True)

    def test_run_summary(self):
        def run(lsb, team):
            return [{"bits_per_colour_value": 0.2, "method": ml.LSB_MATCHING, "ml_auc": lsb, "ws_auc": 0.5},
                    {"bits_per_colour_value": 0.2, "method": ml.TEAM_SAFE, "ml_auc": team, "ws_auc": 0.52}]
        summary = ml.run_summary([run(0.68, 0.60), run(0.62, 0.61), run(0.65, 0.56)])
        self.assertAlmostEqual(summary[1]["ml_auc_mean"], 0.59)
        self.assertEqual((summary[1]["ml_auc_low"], summary[1]["ml_auc_high"]), (0.56, 0.61))
        self.assertAlmostEqual(summary[1]["lsb_matching_minus_this_low"], 0.01)
        self.assertAlmostEqual(summary[1]["lsb_matching_minus_this_high"], 0.09)
        self.assertEqual(summary[0]["lsb_matching_minus_this_low"], "")
        self.assertEqual(summary[1]["ml_auc_each_run"], "0.600 0.610 0.560")
        self.assertEqual(summary[1]["runs"], 3)


class DataTests(unittest.TestCase):
    def test_tiles(self):
        photos = [steganalysis.photo_of(name) for name in TILES]
        self.assertEqual(len(TILES), 225)
        self.assertEqual(len(set(photos)), 15)
        self.assertLessEqual(max(photos.count(p) for p in set(photos)), ml.TILES_PER_PHOTO)
        self.assertTrue(all(t.shape == (128, 128, 3) and t.std() >= ml.FLAT for t in TILES.values()))
        self.assertFalse(any(name in TILES for name in ("retina-0-0", "retina-10-10")))   # plain black corners

    def test_a_photo_is_never_split(self):
        photos = [steganalysis.photo_of(name) for name in TILES]
        folds = ml.photo_folds(photos)
        for photo in set(photos):
            self.assertEqual(len({f for f, p in zip(folds, photos) if p == photo}), 1, photo)
        sizes = np.bincount(folds)
        self.assertEqual(len(sizes), ml.FOLDS)
        self.assertLessEqual(sizes.max() - sizes.min(), 6)                 # about the same size
        np.testing.assert_array_equal(folds, ml.photo_folds(photos))      # the same every run
        tiles = ml.tile_folds(len(photos))
        self.assertEqual(sorted(np.bincount(tiles)), [45] * 5)

    def test_lsb_matching(self):
        tile = TILES["camera-0-0"][:, :, 0]
        bits = 5000
        stego = ml.lsb_matching(tile, bits, np.random.default_rng(8))
        again = np.random.default_rng(8)                                    # replay the same draws
        where = again.choice(tile.size, size=bits, replace=False)
        message = again.integers(0, 2, bits, dtype=np.uint8)
        np.testing.assert_array_equal(stego.reshape(-1)[where] & 1, message)    # the message is there
        change = stego.astype(int) - tile
        self.assertLessEqual(np.abs(change).max(), 1)                       # by one, never more
        self.assertEqual(np.count_nonzero(change), np.count_nonzero(tile.reshape(-1)[where] & 1 != message))
        self.assertGreater(np.count_nonzero(change == 1), 0.4 * np.count_nonzero(change))   # up and down
        self.assertGreater(np.count_nonzero(change == -1), 0.4 * np.count_nonzero(change))
        for value, after in ((0, 1), (255, 254)):                           # never past the end of the range
            edge = ml.lsb_matching(np.full((50, 50), value, np.uint8), 2500, np.random.default_rng(9))
            self.assertEqual(set(np.unique(edge)), {value, after})

    def test_message_size_fits_the_team_method(self):
        self.assertEqual(ml.message_size(TILES["astronaut-0-0"], 0.2), 1228)        # 0.2 fits in colour
        self.assertEqual(ml.message_size(TILES["camera-0-0"], 0.2), 391)            # grey: the most that fits
        self.assertEqual(ml.message_size(TILES["camera-0-0"], 0.2, cap=False), 409)
        self.assertEqual(ml.message_size(TILES["camera-0-0"], 0.1), 204)

    def test_the_team_method_also_hides_its_header(self):
        self.assertEqual(ml.HEADER_AND_CRC, 47)                             # 43-byte header + 4-byte CRC
        key = (ml.TEAM_FLIPS, 0.05)
        data = ml.Data(["camera-0-0", "astronaut-0-0"], ["camera", "astronaut"], np.array([True, False]),
                       np.zeros((2, 3)), np.zeros(2), {key: np.zeros((2, 3))}, {key: np.zeros(2)},
                       {0.05: np.array([102, 307])})
        self.assertAlmostEqual(data.hidden_bits_per_value(ml.TEAM_FLIPS, 0.05),
                               ((102 + 47) * 8 / 16384 + (307 + 47) * 8 / 49152) / 2)    # 0.073 and 0.058
        self.assertAlmostEqual(data.hidden_bits_per_value(ml.LSB_MATCHING, 0.05),
                               (102 * 8 / 16384 + 307 * 8 / 49152) / 2)                  # just under 0.05

    def test_team_pictures_repeat_exactly(self):
        tile = TILES["rocket-0-0"]
        for method in ml.TEAM:
            with self.subTest(method=method):
                one = ml.hide(method, tile, 500, np.random.default_rng(10))
                two = ml.hide(method, tile, 500, np.random.default_rng(10))
                np.testing.assert_array_equal(one, two)                      # the salt comes from the seed
                self.assertLessEqual(int(np.abs(one.astype(int) - tile).max()), 1)
                self.assertTrue((one != tile).any())


class DetectorTests(unittest.TestCase):
    SIZES = [{"picture_side": 128, "scoring": "one tile", "pictures": 225, "photos": 15, "false_alarms": 0.04},
             {"picture_side": 256, "scoring": "median of 128 x 128 tiles", "pictures": 40, "photos": 15,
              "false_alarms": 0.05},
             {"picture_side": 256, "scoring": "whole crop", "pictures": 40, "photos": 15, "false_alarms": 0.5}]

    def setUp(self):
        rng = np.random.default_rng(11)
        clean, stego = synthetic(rng, 80, 0.7)
        self.model = ml.train_ensemble(clean, stego, rng=rng, learners=11, d_sub=60)
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "detector.npz"
        caught = [{"pictures": "Clean (false alarms)", "bits_per_colour_value": "all", "flagged": 0.04},
                  {"pictures": ml.TEAM_SAFE, "bits_per_colour_value": "all", "flagged": 0.3}]
        ml.save_detector(self.model, 0.6, caught, self.path, self.SIZES, worst_photo=0.375)
        self.features = np.vstack([clean, stego])
        self.big = np.random.default_rng(12).integers(0, 256, (600, 800, 3), dtype=np.uint8)

    def tearDown(self):
        ml._LOADED.pop(self.path, None)
        self.folder.cleanup()

    def test_save_and_load_give_the_same_detector(self):
        detector = ml.load_detector(self.path)
        np.testing.assert_array_equal(detector.model.score(self.features), self.model.score(self.features))
        self.assertEqual(detector.threshold, 0.6)
        self.assertEqual(detector.caught, {"Clean (false alarms) @ all": 0.04, f"{ml.TEAM_SAFE} @ all": 0.3})
        self.assertEqual(detector.sizes, {128: (0.04, 225, 15), 256: (0.05, 40, 15)})    # the median rows only
        self.assertEqual(detector.worst_photo, 0.375)
        self.assertLess(self.path.stat().st_size, 200_000)

    def test_a_picture_is_cut_into_128_by_128_tiles(self):
        picture = self.big[:300, :451]                                      # 2 x 3 tiles, centred
        tiles = ml.picture_tiles(picture)
        self.assertEqual(len(tiles), 6)
        np.testing.assert_array_equal(tiles[0], picture[22:150, 33:161])
        np.testing.assert_array_equal(tiles[-1], picture[150:278, 289:417])
        tiles = ml.picture_tiles(self.big)                                  # the centre 512 x 512: 4 x 4 tiles
        self.assertEqual(len(tiles), 16)
        np.testing.assert_array_equal(tiles[0], self.big[44:172, 144:272])
        self.assertEqual(ml.picture_tiles(self.big[:100, :300])[0].shape, (100, 300, 3))   # too small: whole

    def test_the_score_is_the_median_over_the_tiles(self):
        picture = self.big[:300, :451]
        votes = [self.model.score(ml.spam_features(tile))[0] for tile in ml.picture_tiles(picture)]
        self.assertEqual(ml.detector_score(picture, self.path), float(np.median(votes)))

    def test_scores_any_picture_of_at_least_16_by_16(self):
        big = self.big
        pictures = {"16 x 16": big[:16, :16], "17 x 23": big[:17, :23], "grey": big[:40, :40, 0],
                    "with transparency": np.dstack([big[:40, :40], np.full((40, 40), 255, np.uint8)])}
        for name, picture in pictures.items():
            with self.subTest(picture=name):
                score = ml.detector_score(picture, self.path)
                self.assertTrue(0.0 <= score <= 1.0)
        centre = big[44:556, 144:656]                                       # the centre 512 x 512
        self.assertEqual(ml.detector_score(big, self.path), ml.detector_score(centre, self.path))
        for bad in (big[:15, :40], big[:40, :40].astype(float), np.zeros((40, 40, 2), np.uint8)):
            with self.assertRaises(ValueError):
                ml.detector_score(bad, self.path)

    def test_verdict_says_where_its_false_alarm_rate_comes_from(self):
        result = ml.verdict(self.big, self.path)                           # 512 x 512 scored: the 256 row is closest
        self.assertEqual(result["flagged"], result["score"] > 0.6)
        self.assertEqual(result["scored_on"], "median of 16 tile(s) of 128 x 128")
        self.assertEqual(result["false_alarms_in_tests"], 0.05)
        self.assertTrue(result["false_alarms_measured_on"].startswith("2 of 40 clean 256 x 256 pictures from 15 photos"))
        self.assertEqual(result["false_alarms_worst_photo"], 0.375)
        self.assertEqual(result["caught_in_tests"], {ml.TEAM_FLIPS: None, ml.TEAM_SAFE: 0.3})
        self.assertEqual(ml.verdict(self.big[:130, :300], self.path)["false_alarms_in_tests"], 0.04)   # one row of tiles
        small = ml.verdict(self.big[:40, :40], self.path)
        self.assertIsNone(small["false_alarms_in_tests"])
        self.assertIn("not calibrated", small["scored_on"])

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            ml.load_detector(Path(self.folder.name) / "missing.npz")

    def test_the_saved_detector(self):
        if not ml.DETECTOR_FILE.exists():
            self.skipTest("results/ml_detector.npz not made yet (python ml_steganalysis.py)")
        detector = ml.load_detector()
        self.assertTrue(0.0 < detector.threshold < 1.0)
        self.assertLessEqual(detector.caught["Clean (false alarms) @ all"], ml.FALSE_ALARMS)
        self.assertIn(f"{ml.TEAM_SAFE} @ all", detector.caught)
        self.assertIn(128, detector.sizes)
        tile = TILES["moon-0-0"]                                            # a smooth photo: noise shows
        noisy = ml.hide(ml.LSB_MATCHING, tile, hardening.message_bytes(tile, 1.0), np.random.default_rng(13))
        self.assertGreater(ml.detector_score(noisy), ml.detector_score(tile))


class EndToEndTests(unittest.TestCase):
    def test_catches_heavy_plus_minus_one_in_typical_photos_it_never_saw(self):
        # Trained on 12 photos, tested on rocket, coffee (colour) and camera (black-and-white), ordinary
        # photos rather than the two smooth ones where detection is easiest. LSB matching at 0.5 bits per
        # value: the classic WS detector is blind to it, the trained detector is not.
        rng = np.random.default_rng(14)
        clean, stego, ws_clean, ws_stego, held_out = [], [], [], [], []
        for name, tile in TILES.items():
            noisy = ml.hide(ml.LSB_MATCHING, tile, hardening.message_bytes(tile, 0.5), rng)
            clean.append(ml.spam_features(tile))
            stego.append(ml.spam_features(noisy))
            held_out.append(steganalysis.photo_of(name) in ("rocket", "camera", "coffee"))
            if held_out[-1]:
                ws_clean.append(ws_estimate(tile))
                ws_stego.append(ws_estimate(noisy))
        clean, stego, held_out = np.array(clean), np.array(stego), np.array(held_out)
        model = ml.train_ensemble(clean[~held_out], stego[~held_out], rng=rng)
        auc = ml._auc(model.score(clean[held_out]), model.score(stego[held_out]))
        self.assertGreater(auc, 0.75)
        self.assertLess(ml._auc(ws_clean, ws_stego), 0.6)


if __name__ == "__main__":
    unittest.main()
