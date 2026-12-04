"""Machine-learning steganalysis: does a trained detector catch the team's pictures?

The classic detectors of detect.py (chi-square, RS, SPA, WS) each look for one known weakness,
mostly the 2k <-> 2k+1 pattern that flipping last bits leaves. Since about 2010, research has
used a different, "blind" approach: describe every picture with many numbers (features) that
hidden data disturbs a little, then let a classifier learn from examples of clean and stego
pictures where the line between them lies. Nobody tells the detector how the data was hidden;
it is only shown examples. This script builds the standard version of that approach from
scratch in numpy and runs it against the team's picture method.

Features: SPAM, second order, T = 3 (Pevny, Bas and Fridrich, "Steganalysis by subtractive pixel
adjacency matrix", IEEE Transactions on Information Forensics and Security, 2010). In a photo,
neighbouring values are very similar, so the difference between a value and the next one is
small and changes smoothly. SPAM takes these differences in 8 directions (right, left, down, up
and the four diagonals), cuts them to -3..+3, and measures how each difference follows the two
before it: P(next | previous two), a second-order Markov chain with 7 x 7 x 7 = 343 numbers, as
the paper defines it (conditional probabilities). The 4 straight directions are averaged, and so
are the 4 diagonal ones: 2 x 343 = 686 features. Each colour channel is measured separately and
the channels are averaged (a black-and-white picture has one channel). Hidden data adds tiny
independent noise, which makes the chains less regular: for example "flat, flat, flat" (three
differences of 0 in a row) becomes rarer. Some implementations divide the counts by their total
instead (joint probabilities); that variant is measured too, on the same pictures. Because of the
averaging, a picture turned or mirrored gives exactly the same 686 numbers, so training on turned
and mirrored copies (a usual trick) would add nothing; it is not done.

Classifier: the ensemble of Fisher linear discriminants (Kodovsky, Fridrich and Holub, "Ensemble
classifiers for steganalysis of digital media", IEEE Transactions on Information Forensics and
Security, 2012), the standard classifier of the field. 51 small detectors each look at a random
200 of the 686 features and at a random resample of the training pictures (a bootstrap; a clean
picture and its stego versions are always drawn together). Each finds the direction that best
separates clean from stego (Fisher, "The use of multiple measurements in taxonomic problems",
Annals of Eugenics, 1936, with a small ridge term because there are about as many features as
pictures), picks the cut-off with the fewest training errors, and votes. The share of "stego"
votes, from 0 to 1, is the score.

Hiding methods, at 0.05, 0.1 and 0.2 hidden bits per colour value (a black-and-white tile counts
one value per pixel), all with the same message size in a tile:
  Random LSB (flips)        last bits overwritten at random positions (steganalysis.random_lsb).
  LSB matching (±1)         the same, but a value whose last bit is wrong gets +1 or -1 at random
                            (Sharp, "An implementation of key-based digital signal steganography",
                            Information Hiding Workshop, 2001), the textbook answer to the classic
                            detectors.
  Team's method (flips)     Member 1's embed() with last-bit flips (hardening.flips()).
  Team's method (safe ±1)   Member 1's embed() with safe ±1 changes (hardening.plus_minus_one()).
The team's method also hides its 43-byte header and a 4-byte CRC, 47 bytes on top of the message,
so at "0.05" it really carries about 0.07 bits per value in a black-and-white tile and 0.06 in a
colour one (column hidden_bits_per_value). A 128 x 128 black-and-white tile holds at most 391
message bytes with the team's method, less than the 409 bytes of 0.2 bits per value, so at "0.2"
those tiles get 391 bytes (0.19 bits per value) with every method. Colour tiles hold 1269 bytes,
enough for 0.2 (1228 bytes).

Pictures: 128 x 128 tiles of the 15 scikit-image photos of the detection experiment, at most 24
per photo spread evenly over the photo (the retina photo alone has 121), leaving out tiles with
no texture (12 plain black corners of the retina photo, where any change would flatter every
detector): 225 tiles, 113 colour and 112 black-and-white.

Test: 5-fold cross-validation BY PHOTO. The 15 photos are split into 5 groups of 3 with about the
same number of tiles; each group in turn is the test set and the detector is trained on the other
12 photos only, so it is always tested on photos it has never seen, and a clean tile and its
stego versions are always on the same side. Each (method, size) gets its own detector.

Results (each averaged over the 5 folds, with the spread = standard deviation over the folds):
  AUC           chance that a random stego tile scores higher than a random clean one (0.5 = guessing).
  Own cut-off   (false-alarm rate + miss rate) / 2 with the detector's own majority vote, nothing
                tuned on the test photos. This is the honest error.
  P_E           the same error with the BEST threshold chosen on the test tiles themselves, the usual
                measure of the field. With about 45 test tiles of each kind per fold, that choice
                is flattering: a detector that only guesses gets about 0.45, not 0.5 ("chance P_E",
                measured by swapping the clean and stego scores of each pair at random).
  WS            AUC and P_E of the best classic detector (detect.ws_estimate) on the same test tiles.
  Tile split    AUC when the folds are cut by TILE instead of by photo, so other tiles of a test photo
                are in the training set: a leak, shown to measure how much it flatters (research uses
                different pictures from the same source for training and testing).
How sure are these numbers? (1) The whole experiment is run 5 times with new messages, positions,
salts and classifier draws (mean and range). (2) A label-swap test (Fisher, "The Design of
Experiments", 1935): within each clean/stego pair the two scores are swapped at random 2000 times,
which gives the AUC and P_E a detector without any signal would get on these folds, and a p-value.
(3) A photo bootstrap (Efron, "Bootstrap methods: another look at the jackknife", Annals of
Statistics, 1979): the 15 photos are drawn with replacement 2000 times, because tiles of one photo
are not independent; this gives 95% intervals for the pooled AUC, for the share of stego tiles
that score above their own clean tile, and for the gap between LSB matching and the team's method.

Also: by photo, which pictures give the hidden data away, with ONE threshold for all photos (as an
attacker would have to use) next to the AUC within the photo; a detector trained on one method
and tested on the others (does an attacker need the team's code?); the features that move most;
heavy messages (0.5 and 1 bit per value) that check the detector works; the joint SPAM variant;
and one FINAL detector for "is this a picture from the team's method?" (clean against team flips
and team safe ±1, all three sizes). Its number of features per learner is chosen by an inner
cross-validation by photo on the training photos only (nested cross-validation, Varma and Simon,
"Bias in error estimation when using cross-validation for model selection", BMC Bioinformatics,
2006). It is saved to results/ml_detector.npz with its 5%-false-alarm threshold, its catch rates
from cross-validation, its false alarms by photo and by picture size, and it is tried on the
website's gallery (other photos than it learned from: cover-source mismatch, Ker et al., "Moving steganography
and steganalysis from the laboratory into the real world", ACM Workshop on Information Hiding and
Multimedia Security, 2013). The Testing tab can score one uploaded picture with detector_score(pixels)
or verdict(pixels): a picture is scored as the median over its 128 x 128 tiles (inside its centre
512 x 512), so that it looks like the tiles the detector was trained and calibrated on.

Run from the "Member 5" folder:
    python ml_steganalysis.py
Tables, a chart and the detector are saved in the "results" folder (about two minutes).
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from unittest import mock

import numpy as np

import common
from common import image_stego, to_bytes

TILE = 128
TILES_PER_PHOTO = 24                 # spread evenly over each photo; the retina photo alone has 121
FLAT = 2.0                           # a tile whose values vary less than this (standard deviation) is plain
RATES = (0.05, 0.10, 0.20)           # hidden bits per colour value
HEAVY_RATES = (0.5, 1.0)             # beyond the team's capacity: only to check that the detector works
HEADER_AND_CRC = image_stego.HEADER_BYTES + 4   # 47 bytes the team's method hides on top of the message
T = 3                                # SPAM: differences cut to -T..+T
LEVELS = 2 * T + 1
CELLS = LEVELS ** 3                  # 343 transition probabilities per group of directions
FEATURES = 2 * CELLS                 # 686
LEARNERS = 51                        # odd, so the vote never ties
SUBSPACE = 200                       # features seen by each learner
SUBSPACE_CHOICES = (100, 200, 300, 400, 500)    # tried for the final detector
RIDGE = 0.01                         # ridge term, as a share of the average within-class variance
FOLDS = 5
INNER_FOLDS = 4                      # inner cross-validation by photo that chooses the final detector's subspace
FALSE_ALARMS = 0.05                  # the final detector's threshold flags at most 5% of clean tiles
MAX_SIDE = 512                       # an uploaded picture is scored on at most its centre 512 x 512
MIN_SIDE = 16
CROPS = {256: 4, 512: 2}             # size check: crops of each side per photo, spread over the photo
SEED = 686
RUN_SEEDS = (SEED, 1, 2, 3, 4)       # run 1 is the main run; the others use new pictures and classifier draws
SWAPS = 2000                         # label-swap test
BOOTSTRAPS = 2000                    # photo bootstrap
SMOOTH_PHOTOS = ("moon", "cell")     # the two smooth black-and-white photos where most of the signal is
DETECTOR_FILE = common.RESULTS / "ml_detector.npz"

RANDOM_LSB = "Random LSB (flips)"
LSB_MATCHING = "LSB matching (±1)"
TEAM_FLIPS = "Team's method (flips)"
TEAM_SAFE = "Team's method (safe ±1)"
METHODS = (RANDOM_LSB, LSB_MATCHING, TEAM_FLIPS, TEAM_SAFE)
TEAM = (TEAM_FLIPS, TEAM_SAFE)
SHORT = {RANDOM_LSB: "random_lsb", LSB_MATCHING: "lsb_matching", TEAM_FLIPS: "team_flips", TEAM_SAFE: "team_safe"}


# =================================================================== SPAM features

def _straight(values: np.ndarray) -> np.ndarray:
    """Codes 0..342 of (D[j], D[j+1], D[j+2]) along each row, D[j] = value[j] - value[j+1], cut to -T..T."""
    d = np.clip(values[:, :-1] - values[:, 1:], -T, T) + T
    return (d[:, :-2] * LEVELS + d[:, 1:-1]) * LEVELS + d[:, 2:]


def _diagonal(values: np.ndarray) -> np.ndarray:
    """The same along the down-right diagonals."""
    d = np.clip(values[:-1, :-1] - values[1:, 1:], -T, T) + T
    return (d[:-2, :-2] * LEVELS + d[1:-1, 1:-1]) * LEVELS + d[2:, 2:]


def _markov(codes: np.ndarray, joint: bool = False) -> np.ndarray:
    """P(third difference | first two) for each channel: shape (channels, 343), the paper's definition.
    A pair of first two differences that never occurs gets probabilities 0. With joint=True, the
    counts are divided by their total instead: P(first, second, third)."""
    channels = codes.shape[-1]
    shifted = codes + CELLS * np.arange(channels)
    counts = np.bincount(shifted.reshape(-1), minlength=CELLS * channels).reshape(channels, LEVELS * LEVELS, LEVELS)
    totals = counts.sum(axis=(1, 2) if joint else 2, keepdims=True)
    return np.divide(counts, totals, out=np.zeros(counts.shape), where=totals > 0).reshape(channels, CELLS)


def _channels(pixels: np.ndarray) -> np.ndarray:
    """H x W x C signed values: one channel for a grey picture (also when R = G = B), else red, green, blue."""
    a = np.asarray(pixels)
    if a.ndim == 2:
        a = a[:, :, None]
    a = a[:, :, :3]
    if a.shape[2] == 3 and np.array_equal(a[:, :, 0], a[:, :, 1]) and np.array_equal(a[:, :, 1], a[:, :, 2]):
        a = a[:, :, :1]
    return a.astype(np.int16)


def spam_features(pixels: np.ndarray, joint: bool = False) -> np.ndarray:
    """The 686 SPAM features of a picture (H x W x 3, H x W x 4 or H x W, at least 4 x 4).

    The first 343 are the straight directions (right, left, down, up), the last 343 the diagonal
    ones. Each direction is the same calculation on a turned or mirrored view of the picture.
    joint=True gives the variant normalised by the total count (see _markov)."""
    a = _channels(pixels)
    if a.shape[0] < 4 or a.shape[1] < 4:
        raise ValueError("SPAM needs a picture of at least 4 x 4")
    flipped, mirrored = a[::-1], a[:, ::-1]
    straight = (a, mirrored, a.transpose(1, 0, 2), flipped.transpose(1, 0, 2))   # right, left, down, up
    diagonal = (a, a[::-1, ::-1], mirrored, flipped)                            # the four diagonals
    features = np.concatenate([np.mean([_markov(_straight(v), joint) for v in straight], axis=0),
                               np.mean([_markov(_diagonal(v), joint) for v in diagonal], axis=0)], axis=1)
    return features.mean(axis=0)


def joint_spam_features(pixels: np.ndarray) -> np.ndarray:
    return spam_features(pixels, joint=True)


def feature_name(index: int) -> str:
    """A readable name, such as "straight: P(next 0 | previous 0, 0)"."""
    group = "straight" if index < CELLS else "diagonal"
    first, second, third = np.unravel_index(index % CELLS, (LEVELS,) * 3)
    return f"{group}: P(next {third - T:+d} | previous {first - T:+d}, {second - T:+d})".replace("+0", "0")


# ======================================================================== metrics

def _best_threshold(clean: np.ndarray, stego: np.ndarray) -> tuple[float, float]:
    """The cut-off t ("stego" when score > t) with the lowest (false-alarm rate + miss rate) / 2,
    and that error. Equal scores are never split, so t always lies between two different scores."""
    values = np.concatenate([clean, stego])
    is_stego = np.concatenate([np.zeros(clean.size), np.ones(stego.size)])
    order = np.argsort(values, kind="stable")
    values, is_stego = values[order], is_stego[order]
    stego_below = np.concatenate([[0.0], np.cumsum(is_stego)])          # cut just before position k
    clean_below = np.arange(values.size + 1) - stego_below
    error = (stego_below / stego.size + (clean.size - clean_below) / clean.size) / 2
    allowed = np.concatenate([[True], values[1:] > values[:-1], [True]])
    k = int(np.argmin(np.where(allowed, error, np.inf)))
    if k == 0:
        return -np.inf, float(error[0])
    if k == values.size:
        return np.inf, float(error[k])
    return float((values[k - 1] + values[k]) / 2), float(error[k])


def p_error(clean, stego) -> float:
    """P_E: min over thresholds of (false-alarm rate + miss rate) / 2. 0 = perfect; a detector without
    signal gets a little below 0.5 on a small test set, because the threshold is chosen on it."""
    return _best_threshold(np.asarray(clean, float), np.asarray(stego, float))[1]


def p_errors(clean: np.ndarray, stego: np.ndarray) -> np.ndarray:
    """P_E of each row of (repeats x n) clean scores and (repeats x m) stego scores, all at once."""
    clean, stego = np.atleast_2d(clean).astype(float), np.atleast_2d(stego).astype(float)
    values = np.concatenate([clean, stego], axis=1)
    is_stego = np.concatenate([np.zeros(clean.shape), np.ones(stego.shape)], axis=1)
    order = np.argsort(values, axis=1, kind="stable")
    values, is_stego = np.take_along_axis(values, order, 1), np.take_along_axis(is_stego, order, 1)
    stego_below = np.concatenate([np.zeros((len(values), 1)), np.cumsum(is_stego, axis=1)], axis=1)
    clean_below = np.arange(values.shape[1] + 1) - stego_below
    error = (stego_below / stego.shape[1] + (clean.shape[1] - clean_below) / clean.shape[1]) / 2
    edge = np.ones((len(values), 1), bool)
    allowed = np.concatenate([edge, values[:, 1:] > values[:, :-1], edge], axis=1)
    return np.where(allowed, error, np.inf).min(axis=1)


def error_at(clean, stego, threshold: float) -> float:
    """(false-alarm rate + miss rate) / 2 for a fixed cut-off ("stego" when score > threshold)."""
    return float((np.mean(np.asarray(clean) > threshold) + np.mean(np.asarray(stego) <= threshold)) / 2)


def _auc(clean, stego) -> float:
    import steganalysis

    return steganalysis.auc(list(clean), list(stego))


def aucs(clean: np.ndarray, stego: np.ndarray) -> np.ndarray:
    """AUC of each row of (repeats x n) clean and (repeats x m) stego scores (ties count half)."""
    diff = np.atleast_2d(stego)[:, :, None] - np.atleast_2d(clean)[:, None, :]
    return ((diff > 0).sum(axis=(1, 2)) + 0.5 * (diff == 0).sum(axis=(1, 2))) / (diff.shape[1] * diff.shape[2])


def above_own_cover(clean, stego) -> float:
    """Share of stego tiles that score higher than their own clean tile (row i against row i; ties
    count half). 0.5 means the detector cannot tell a picture from its own stego version."""
    clean, stego = np.asarray(clean, float), np.asarray(stego, float)
    return float(np.mean((stego > clean) + 0.5 * (stego == clean)))


def alarm_threshold(clean_scores: np.ndarray, false_alarms: float = FALSE_ALARMS) -> float:
    """The lowest threshold that flags at most `false_alarms` of the clean pictures ("stego" when
    score > threshold)."""
    clean_scores = np.asarray(clean_scores, float)
    candidates = np.unique(np.concatenate([[0.0], clean_scores]))
    return float(next(t for t in candidates if np.mean(clean_scores > t) <= false_alarms))


# ===================================================================== the ensemble

@dataclass
class Ensemble:
    """A trained FLD ensemble. Features are first standardised with the training mean and spread."""
    mean: np.ndarray            # (686,)
    scale: np.ndarray           # (686,)
    subspaces: np.ndarray       # (learners, d_sub) feature numbers seen by each learner
    weights: np.ndarray         # (learners, d_sub) Fisher direction of each learner
    thresholds: np.ndarray      # (learners,) cut-off of each learner
    oob_error: float = float("nan")

    def projections(self, features: np.ndarray) -> np.ndarray:
        z = (np.atleast_2d(features) - self.mean) / self.scale
        dense = np.zeros((self.mean.size, len(self.thresholds)))
        dense[self.subspaces, np.arange(len(self.thresholds))[:, None]] = self.weights
        return z @ dense

    def votes(self, features: np.ndarray) -> np.ndarray:
        return self.projections(features) > self.thresholds

    def score(self, features: np.ndarray) -> np.ndarray:
        """Share of the learners that vote "stego", for each row of features (0 to 1)."""
        return self.votes(features).mean(axis=1)


def _fisher(clean: np.ndarray, stego: np.ndarray, ridge: float) -> np.ndarray:
    """Fisher's direction (S_clean + S_stego + ridge)^-1 (mean_stego - mean_clean)."""
    centred_clean, centred_stego = clean - clean.mean(axis=0), stego - stego.mean(axis=0)
    scatter = (centred_clean.T @ centred_clean / max(len(clean) - 1, 1)
               + centred_stego.T @ centred_stego / max(len(stego) - 1, 1))
    scatter[np.diag_indices_from(scatter)] += ridge * max(np.trace(scatter) / len(scatter), 1e-12)
    return np.linalg.solve(scatter, stego.mean(axis=0) - clean.mean(axis=0))


def train_ensemble(clean: np.ndarray, stego: np.ndarray, stego_of: np.ndarray | None = None,
                   rng: np.random.Generator | None = None, learners: int = LEARNERS, d_sub: int = SUBSPACE,
                   ridge: float = RIDGE) -> Ensemble:
    """Train the ensemble on clean features (n x d) and stego features (m x d).

    stego_of[i] is the clean row that stego row i was made from (default: row i, one stego per clean
    picture). Each learner's bootstrap draws clean pictures, and every stego version of a drawn
    picture comes with it, so a cover and its stego versions are never split. The cut-off of each
    learner minimises (false alarms + misses) / 2, which is its training error when the classes
    are the same size and stays fair when there are several stego versions per clean picture."""
    rng = rng or np.random.default_rng(SEED)
    clean, stego = np.asarray(clean, float), np.asarray(stego, float)
    stego_of = np.arange(len(stego)) if stego_of is None else np.asarray(stego_of)
    everything = np.vstack([clean, stego])
    mean, scale = everything.mean(axis=0), everything.std(axis=0)
    scale[scale < 1e-12] = 1.0                                    # a feature that never changes stays 0
    z_clean, z_stego = (clean - mean) / scale, (stego - mean) / scale
    z_all = np.vstack([z_clean, z_stego])
    d_sub = min(d_sub, clean.shape[1])
    subspaces = np.empty((learners, d_sub), np.int64)
    weights = np.empty((learners, d_sub))
    thresholds = np.empty(learners)
    oob_votes = np.zeros(len(z_all))
    oob_count = np.zeros(len(z_all))
    for k in range(learners):
        drawn = np.bincount(rng.integers(0, len(clean), len(clean)), minlength=len(clean))
        clean_rows = np.repeat(np.arange(len(clean)), drawn)
        stego_rows = np.repeat(np.arange(len(stego)), drawn[stego_of])
        subspace = np.sort(rng.choice(clean.shape[1], d_sub, replace=False))
        a, b = z_clean[clean_rows][:, subspace], z_stego[stego_rows][:, subspace]
        w = _fisher(a, b, ridge)
        thresholds[k] = _best_threshold(a @ w, b @ w)[0]
        subspaces[k], weights[k] = subspace, w
        out = np.concatenate([drawn == 0, drawn[stego_of] == 0])  # pictures this learner never saw
        if out.any():
            oob_votes[out] += z_all[out][:, subspace] @ w > thresholds[k]
            oob_count[out] += 1
    seen = oob_count > 0
    is_stego = np.arange(len(z_all)) >= len(clean)
    oob = float("nan")
    if (seen & ~is_stego).any() and (seen & is_stego).any():
        says_stego = oob_votes[seen] / oob_count[seen] > 0.5
        truth = is_stego[seen]
        oob = float((np.mean(says_stego[~truth]) + np.mean(~says_stego[truth])) / 2)
    return Ensemble(mean, scale, subspaces, weights, thresholds, oob)


def _subset(clean: np.ndarray, stego: np.ndarray, stego_of: np.ndarray, keep: np.ndarray):
    """The clean rows in the boolean mask `keep` and all their stego versions, stego_of renumbered."""
    stego_keep = keep[stego_of]
    position = np.cumsum(keep) - 1
    return clean[keep], stego[stego_keep], position[stego_of[stego_keep]]


def tuned_ensemble(clean, stego, stego_of, rng, choices=SUBSPACE_CHOICES, groups=None) -> tuple[Ensemble, list[dict]]:
    """Train with each number of features per learner (d_sub) and keep the best one.

    With groups (the photo of each clean row), each choice is scored by an inner cross-validation by
    photo on these training pictures only: the pooled AUC of the inner out-of-fold scores. The choice
    therefore never sees a test photo and is not flattered by tiles of the same photo. Without groups
    it uses Kodovsky et al.'s out-of-bag error, whose left-out pictures can share a photo with the
    pictures a learner saw. Ties go to the smaller d_sub. The out-of-bag error is reported either way."""
    clean, stego = np.asarray(clean, float), np.asarray(stego, float)
    stego_of = np.arange(len(stego)) if stego_of is None else np.asarray(stego_of)
    inner = None
    if groups is not None:
        groups = list(groups)
        if len(set(groups)) < 2:
            raise ValueError("an inner cross-validation by photo needs at least 2 photos")
        inner = photo_folds(groups, min(INNER_FOLDS, len(set(groups))))
    trained = []
    for d in choices:
        row = {"features_per_learner": d}
        if inner is not None:
            clean_scores, stego_scores = np.empty(len(clean)), np.empty(len(stego))
            for fold in np.unique(inner):
                keep = inner != fold
                model = train_ensemble(*_subset(clean, stego, stego_of, keep), rng, d_sub=d)
                clean_scores[~keep] = model.score(clean[~keep])
                stego_scores[~keep[stego_of]] = model.score(stego[~keep[stego_of]])
            row["inner_cv_auc"] = _auc(clean_scores, stego_scores)
        model = train_ensemble(clean, stego, stego_of, rng, d_sub=d)
        row["out_of_bag_error"] = model.oob_error
        trained.append((row, model))
    if inner is not None:
        best = max(trained, key=lambda pair: pair[0]["inner_cv_auc"])
    else:
        best = min(trained, key=lambda pair: pair[0]["out_of_bag_error"])
    return best[1], [row for row, _ in trained]


# ============================================================ grouped cross-validation

def photo_folds(photos: list[str], folds: int = FOLDS, seed: int = SEED) -> np.ndarray:
    """Fold number of each tile. Whole photos go to the fold with the fewest tiles so far (biggest
    photos first, ties in a seeded random order), so every fold has about the same number of tiles."""
    rng = np.random.default_rng(seed)
    names, counts = np.unique(photos, return_counts=True)
    order = sorted(rng.permutation(len(names)), key=lambda i: -counts[i])
    sizes, fold_of_photo = np.zeros(folds, int), {}
    for i in order:
        fold = int(np.argmin(sizes))
        fold_of_photo[names[i]] = fold
        sizes[fold] += counts[i]
    return np.array([fold_of_photo[p] for p in photos])


def tile_folds(count: int, folds: int = FOLDS, seed: int = SEED) -> np.ndarray:
    """Fold number of each tile when tiles (not photos) are shuffled into folds: the leaky split,
    where other tiles of a test photo are in the training set. A tile and its stego versions stay together."""
    return np.random.default_rng(seed).permutation(count) % folds


# ===================================================================== hiding methods

def lsb_matching(values: np.ndarray, bits: int, rng: np.random.Generator) -> np.ndarray:
    """LSB matching (±1 embedding): random positions get a random message bit; where the last bit is
    wrong the value moves by +1 or -1 at random (0 can only go up, 255 only down)."""
    out = values.copy().reshape(-1)
    where = rng.choice(out.size, size=bits, replace=False)
    message = rng.integers(0, 2, bits, dtype=np.uint8)
    wrong = where[(out[where] & 1) != message]
    step = rng.choice(np.array([-1, 1], np.int16), size=wrong.size)
    current = out[wrong].astype(np.int16)
    step[current == 0], step[current == 255] = 1, -1
    out[wrong] = (current + step).astype(np.uint8)
    return out.reshape(values.shape)


def message_size(pixels: np.ndarray, rate: float, cap: bool = True) -> int:
    """Message bytes hidden at a rate (hidden bits per colour value), capped at what the team's method holds."""
    import hardening

    size = hardening.message_bytes(pixels, rate)
    if cap:
        room = image_stego.capacity(to_bytes(common.Image.fromarray(pixels)), encrypted=False).max_message_bytes
        size = min(size, room)
    return size


@contextmanager
def seeded_salt(rng: np.random.Generator):
    """embed() draws a random salt (which picks the route); drawing it from a seeded generator makes
    every run of this experiment give exactly the same pictures."""
    with mock.patch("os.urandom", side_effect=lambda n: rng.bytes(n)):
        yield


def hide(method: str, pixels: np.ndarray, size: int, rng: np.random.Generator) -> np.ndarray:
    """A stego version of a picture with `size` random message bytes hidden by one of the four methods."""
    import hardening
    import steganalysis

    if method in TEAM:
        message = rng.integers(0, 256, size, dtype=np.uint8).tobytes()
        block = hardening.flips() if method == TEAM_FLIPS else hardening.plus_minus_one(rng, safe=True)
        with seeded_salt(rng), block:
            return hardening.embed_pixels(pixels, message)
    values = steganalysis._values(pixels)          # one grey channel, or all three colour channels
    write = steganalysis.random_lsb if method == RANDOM_LSB else lsb_matching
    out = write(values, size * 8, rng)
    return np.stack([out] * 3, axis=-1) if out.ndim == 2 else out


# ========================================================================== pictures

def experiment_tiles(limit: int = TILES_PER_PHOTO, size: int = TILE) -> dict[str, np.ndarray]:
    """size x size photo tiles with texture, at most `limit` per photo, spread evenly over the photo."""
    import steganalysis

    every = steganalysis.photo_tiles(size, None)
    chosen = {}
    for photo in steganalysis.PHOTOS:
        names = [n for n in every if steganalysis.photo_of(n) == photo and every[n].std() >= FLAT]
        if not names:
            continue
        picks = np.unique(np.linspace(0, len(names) - 1, min(limit, len(names))).round().astype(int))
        chosen.update({names[i]: every[names[i]] for i in picks})
    return chosen


@dataclass
class Data:
    names: list[str]
    photos: list[str]
    grey: np.ndarray                                # (n,) black-and-white tile
    clean: np.ndarray                               # (n, 686)
    clean_ws: np.ndarray                            # (n,)
    stego: dict[tuple[str, float], np.ndarray]      # (method, rate) -> (n, 686), row i made from tile i
    stego_ws: dict[tuple[str, float], np.ndarray]
    sizes: dict[float, np.ndarray] = field(default_factory=dict)   # rate -> message bytes of each tile

    def methods(self) -> list[str]:
        return [m for m in METHODS if any(key[0] == m for key in self.stego)]

    def rates(self) -> list[float]:
        return sorted({rate for _, rate in self.stego})

    def hidden_bits_per_value(self, method: str, rate: float) -> float:
        """Average hidden bits per usable value, counting the team's 47-byte header and CRC."""
        if rate not in self.sizes:
            return float("nan")
        values = np.where(self.grey, TILE * TILE, TILE * TILE * 3)
        extra = HEADER_AND_CRC if method in TEAM else 0
        return float(np.mean((self.sizes[rate] + extra) * 8 / values))


def build_data(tiles: dict[str, np.ndarray], rng: np.random.Generator, rates=RATES, methods=METHODS,
               cap: bool = True, features=spam_features) -> Data:
    """Features and WS readings of every clean tile and of its stego versions."""
    import steganalysis
    from detect import ws_estimate

    names = list(tiles)
    clean = np.array([features(tiles[n]) for n in names])
    clean_ws = np.array([ws_estimate(tiles[n]) for n in names])
    stego, stego_ws, sizes = {}, {}, {}
    for rate in rates:
        sizes[rate] = np.array([message_size(tiles[n], rate, cap) for n in names])
        for method in methods:
            made = [hide(method, tiles[n], int(size), rng) for n, size in zip(names, sizes[rate])]
            stego[method, rate] = np.array([features(p) for p in made])
            stego_ws[method, rate] = np.array([ws_estimate(p) for p in made])
    grey = np.array([steganalysis.is_grey(tiles[n]) for n in names])
    return Data(names, [steganalysis.photo_of(n) for n in names], grey, clean, clean_ws, stego, stego_ws, sizes)


# ======================================================================== experiment

def _spread(values: list[float]) -> tuple[float, float]:
    return float(np.mean(values)), float(np.std(values, ddof=1)) if len(values) > 1 else 0.0


def _rounded(rows: list[dict], digits: int = 3) -> list[dict]:
    """Rows for the CSV files and the printout: 3 decimals (4 for p-values, which can be 1 / 2001)."""
    return [{k: round(v, digits + k.startswith("p_value")) if isinstance(v, float) else v for k, v in row.items()}
            for row in rows]


def cross_validate(data: Data, rng: np.random.Generator, leaky_split: bool = True) -> tuple[list[dict], list[dict], dict]:
    """One detector per (method, rate) and fold, folds cut by photo; plus the same with folds cut by tile.

    Returns the main table, the transfer table (trained on one method, tested on each method at the
    same size) and the out-of-fold scores: (method, rate) -> (clean scores, stego scores)."""
    by_photo, by_tile = photo_folds(data.photos), tile_folds(len(data.names))
    methods = data.methods()
    rows, transfer, out_of_fold = [], [], {}
    for rate in data.rates():
        for trained in methods:
            folds = {"ml_auc": [], "ml_pe": [], "ml_own": [], "ws_auc": [], "ws_pe": [], "tile_split": []}
            tested = {method: [] for method in methods}
            clean_scores, stego_scores = np.empty(len(data.names)), np.empty(len(data.names))
            for fold in range(FOLDS):
                train, test = by_photo != fold, by_photo == fold
                model = train_ensemble(data.clean[train], data.stego[trained, rate][train], rng=rng)
                clean_scores[test] = model.score(data.clean[test])
                for method in methods:
                    tested[method].append(_auc(clean_scores[test], model.score(data.stego[method, rate][test])))
                stego_scores[test] = model.score(data.stego[trained, rate][test])
                c, s = clean_scores[test], stego_scores[test]
                folds["ml_auc"].append(_auc(c, s))
                folds["ml_pe"].append(p_error(c, s))
                folds["ml_own"].append(error_at(c, s, 0.5))
                ws_clean, ws_stego = data.clean_ws[test], data.stego_ws[trained, rate][test]
                folds["ws_auc"].append(_auc(ws_clean, ws_stego))
                folds["ws_pe"].append(p_error(ws_clean, ws_stego))
                if leaky_split:                                         # the leaky split, for comparison
                    train, test = by_tile != fold, by_tile == fold
                    lab = train_ensemble(data.clean[train], data.stego[trained, rate][train], rng=rng)
                    folds["tile_split"].append(_auc(lab.score(data.clean[test]),
                                                    lab.score(data.stego[trained, rate][test])))
            out_of_fold[trained, rate] = clean_scores, stego_scores
            row = {"bits_per_colour_value": rate, "method": trained,
                   "hidden_bits_per_value": data.hidden_bits_per_value(trained, rate)}
            for key, label in (("ml_auc", "ml_auc"), ("ml_own", "ml_error_own_cutoff"), ("ml_pe", "ml_p_e"),
                               ("ws_auc", "ws_auc"), ("ws_pe", "ws_p_e"), ("tile_split", "ml_auc_tile_split_leak")):
                if folds[key]:
                    row[label], row[label + "_spread"] = _spread(folds[key])
            rows.append(row)
            for method in methods:
                mean, spread = _spread(tested[method])
                transfer.append({"bits_per_colour_value": rate, "trained_on": trained, "tested_on": method,
                                 "ml_auc": mean, "ml_auc_spread": spread})
    return rows, transfer, out_of_fold


def _photo_weights(photos: list[str], rng: np.random.Generator, draws: int = BOOTSTRAPS) -> np.ndarray:
    """(draws x tiles) weights of a photo bootstrap: each draw picks the photos with replacement, and
    each tile counts as often as its photo was picked."""
    names, index = np.unique(photos, return_inverse=True)
    picked = rng.integers(0, len(names), (draws, len(names)))
    counts = np.stack([np.bincount(p, minlength=len(names)) for p in picked])
    return counts[:, index].astype(float)


def _weighted_aucs(clean: np.ndarray, stego: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Pooled AUC under each row of bootstrap weights (the same weight for a tile and its stego version)."""
    wins = (stego[None, :] > clean[:, None]) + 0.5 * (stego[None, :] == clean[:, None])   # clean i, stego j
    return np.einsum("bi,ij,bj->b", weights, wins, weights) / weights.sum(axis=1) ** 2


def chance_check(data: Data, out_of_fold: dict, rng: np.random.Generator, swaps: int = SWAPS,
                 draws: int = BOOTSTRAPS) -> list[dict]:
    """How far from guessing are the cross-validated results?

    Label swaps: within each clean/stego pair the two scores are swapped at random, which is what a
    detector without any signal would produce; this gives the chance level of the fold-averaged AUC
    and P_E on these very folds, and a p-value for the AUC (tiles counted as independent). Photo
    bootstrap: 95% intervals of the pooled AUC, of the share of stego tiles above their own clean
    tile, and of the gap to LSB matching (photos counted as the independent units)."""
    folds = photo_folds(data.photos)
    weights = _photo_weights(data.photos, rng, draws)
    smooth = np.isin(data.photos, SMOOTH_PHOTOS)
    rows, boot = [], {}
    for rate in data.rates():
        for method in data.methods():
            c, s = out_of_fold[method, rate]
            swap = rng.random((swaps, len(c))) < 0.5
            null_c, null_s = np.where(swap, s, c), np.where(swap, c, s)
            null_auc = np.mean([aucs(null_c[:, folds == f], null_s[:, folds == f]) for f in range(FOLDS)], axis=0)
            null_pe = np.mean([p_errors(null_c[:, folds == f], null_s[:, folds == f]) for f in range(FOLDS)], axis=0)
            fold_auc = float(np.mean([_auc(c[folds == f], s[folds == f]) for f in range(FOLDS)]))
            fold_pe = float(np.mean([p_error(c[folds == f], s[folds == f]) for f in range(FOLDS)]))
            boot[method, rate] = _weighted_aucs(c, s, weights)
            wins = (s > c) + 0.5 * (s == c)
            own = weights @ wins / weights.sum(axis=1)
            rows.append({"bits_per_colour_value": rate, "method": method,
                         "ml_auc": fold_auc, "chance_auc_95th_percentile": float(np.quantile(null_auc, 0.95)),
                         "p_value_label_swap": float((1 + np.sum(null_auc >= fold_auc)) / (1 + swaps)),
                         "ml_p_e": fold_pe, "chance_p_e": float(null_pe.mean()),
                         "chance_p_e_5th_percentile": float(np.quantile(null_pe, 0.05)),
                         "pooled_auc": _auc(c, s),
                         "pooled_auc_low": float(np.quantile(boot[method, rate], 0.025)),
                         "pooled_auc_high": float(np.quantile(boot[method, rate], 0.975)),
                         "pooled_auc_without_moon_cell": _auc(c[~smooth], s[~smooth]),
                         "above_own_cover": float(wins.mean()),
                         "above_own_cover_low": float(np.quantile(own, 0.025)),
                         "above_own_cover_high": float(np.quantile(own, 0.975))})
    for row in rows:
        rate, method = row["bits_per_colour_value"], row["method"]
        reference = next((r for r in rows if r["method"] == LSB_MATCHING and r["bits_per_colour_value"] == rate), None)
        if reference is None or method not in TEAM:
            row["lsb_matching_minus_this"] = row["gap_low"] = row["gap_high"] = ""
            continue
        gap = boot[LSB_MATCHING, rate] - boot[method, rate]          # the same photos in every draw: paired
        row["lsb_matching_minus_this"] = reference["pooled_auc"] - row["pooled_auc"]
        row["gap_low"], row["gap_high"] = float(np.quantile(gap, 0.025)), float(np.quantile(gap, 0.975))
    return rows


def by_photo(data: Data, out_of_fold: dict, rate: float = 0.20) -> list[dict]:
    """For each method and photo, from the cross-validated scores (every photo is scored by a detector
    that never saw it): the AUC within the photo, the share of its stego tiles that beat their own
    clean tile, and the share of its clean and stego tiles flagged with ONE threshold for all photos
    (the one that flags 5% of all clean tiles) and with the detector's own cut-off (half the votes)."""
    import steganalysis

    photos = np.array(data.photos)
    rows = []
    for method in data.methods():
        clean_scores, stego_scores = out_of_fold[method, rate]
        threshold = alarm_threshold(clean_scores)
        for photo in steganalysis.PHOTOS:
            tiles = photos == photo
            if not tiles.any():
                continue
            c, s = clean_scores[tiles], stego_scores[tiles]
            rows.append({"bits_per_colour_value": rate, "method": method, "photo": photo, "tiles": int(tiles.sum()),
                         "black_and_white": bool(data.grey[tiles].all()),
                         "ml_auc_within_photo": _auc(c, s), "ml_above_own_cover": above_own_cover(c, s),
                         "threshold_5pct": threshold,
                         "ml_clean_flagged_5pct": float(np.mean(c > threshold)),
                         "ml_stego_flagged_5pct": float(np.mean(s > threshold)),
                         "ml_clean_above_half_votes": float(np.mean(c > 0.5)),
                         "ml_stego_above_half_votes": float(np.mean(s > 0.5)),
                         "ws_auc_within_photo": _auc(data.clean_ws[tiles], data.stego_ws[method, rate][tiles])})
    return rows


def moving_features(data: Data, rate: float = 0.20, top: int = 3) -> list[dict]:
    """The features that hidden data moves most, measured against each tile's own clean version:
    mean change divided by the spread of the change over the tiles (a paired t-like ratio)."""
    rows = []
    for method in data.methods():
        change = data.stego[method, rate] - data.clean
        spread = change.std(axis=0, ddof=1)
        ratio = np.divide(change.mean(axis=0), spread, out=np.zeros(change.shape[1]), where=spread > 0)
        for index in np.argsort(-np.abs(ratio), kind="stable")[:top]:
            rows.append({"bits_per_colour_value": rate, "method": method, "feature": feature_name(int(index)),
                         "clean_mean": float(data.clean[:, index].mean()),
                         "stego_mean": float(data.stego[method, rate][:, index].mean()),
                         "change_over_spread": float(ratio[index])})
    return rows


def repeat_runs(tiles: dict[str, np.ndarray], first: list[dict], seeds=RUN_SEEDS) -> list[dict]:
    """The main experiment again with other seeds (new messages, positions, salts and classifier
    draws); `first` is the table of the main run (seeds[0]). Returns the summary over all runs."""
    runs = [first]
    for seed in seeds[1:]:
        rng = np.random.default_rng(seed)
        runs.append(cross_validate(build_data(tiles, rng), rng)[0])
    return run_summary(runs)


def run_summary(runs: list[list[dict]]) -> list[dict]:
    """Mean, lowest and highest value over runs for each (rate, method), and the gap to LSB matching
    in the same run (LSB matching AUC minus this method's AUC)."""
    summary = []
    for index, row in enumerate(runs[0]):
        rate, method = row["bits_per_colour_value"], row["method"]
        same = [run[index] for run in runs]
        out = {"bits_per_colour_value": rate, "method": method, "runs": len(runs)}
        for key in ("ml_auc", "ml_error_own_cutoff", "ml_p_e", "ws_auc", "ml_auc_tile_split_leak"):
            values = np.array([r[key] for r in same if key in r])
            if values.size:
                out[key + "_mean"], out[key + "_low"], out[key + "_high"] = \
                    float(values.mean()), float(values.min()), float(values.max())
        out["ml_auc_each_run"] = " ".join(f"{r['ml_auc']:.3f}" for r in same)
        reference = [next((r for r in run if r["method"] == LSB_MATCHING and r["bits_per_colour_value"] == rate), None)
                     for run in runs]
        if method in TEAM and all(reference):
            gaps = np.array([ref["ml_auc"] - r["ml_auc"] for ref, r in zip(reference, same)])
            out["lsb_matching_minus_this_low"], out["lsb_matching_minus_this_high"] = float(gaps.min()), float(gaps.max())
        else:
            out["lsb_matching_minus_this_low"] = out["lsb_matching_minus_this_high"] = ""
        summary.append(out)
    return summary


def spam_variant(tiles: dict[str, np.ndarray], first: list[dict]) -> list[dict]:
    """The joint SPAM variant on exactly the same pictures and with exactly the same classifier draws as
    the main run (same seed; feature values do not change any random draw)."""
    rng = np.random.default_rng(SEED)
    joint = cross_validate(build_data(tiles, rng, features=joint_spam_features), rng)[0]
    return [{"bits_per_colour_value": a["bits_per_colour_value"], "method": a["method"],
             "ml_auc_conditional": a["ml_auc"], "ml_auc_joint": b["ml_auc"], "change": b["ml_auc"] - a["ml_auc"]}
            for a, b in zip(first, joint)]


# ==================================================================== final detector

def _team_training_set(data: Data, rows: np.ndarray):
    """Clean tiles and all their team stego versions (flips and safe ±1, every rate) for the tiles in
    the boolean mask `rows`."""
    keys = [(method, rate) for method in TEAM for rate in RATES]
    stego = np.vstack([data.stego[key][rows] for key in keys])
    return data.clean[rows], stego, np.tile(np.arange(int(rows.sum())), len(keys))


@dataclass
class FinalResult:
    model: Ensemble                     # trained on every tile
    threshold: float                    # flags at most 5% of clean tiles in cross-validation by photo
    folds: np.ndarray                   # fold (by photo) of each tile
    fold_models: list[Ensemble]         # fold_models[f] never saw the photos of fold f
    clean_scores: np.ndarray            # cross-validated
    stego_scores: dict                  # (method, rate) -> cross-validated scores
    caught: list[dict]
    choice: list[dict]


def final_detector(data: Data, rng: np.random.Generator) -> FinalResult:
    """Cross-validate the recipe by photo (features per learner chosen inside each fold by an inner
    cross-validation on its training photos) to get the 5% threshold and the catch rates, then
    train on every tile with the same recipe."""
    folds = photo_folds(data.photos)
    photos = np.array(data.photos)
    clean_scores = np.empty(len(data.names))
    stego_scores = {key: np.empty(len(data.names)) for key in data.stego}
    fold_models, chosen = [], []
    for fold in range(FOLDS):
        train, test = folds != fold, folds == fold
        model, _ = tuned_ensemble(*_team_training_set(data, train), rng, groups=photos[train])
        fold_models.append(model)
        chosen.append(model.subspaces.shape[1])
        clean_scores[test] = model.score(data.clean[test])
        for key in data.stego:
            stego_scores[key][test] = model.score(data.stego[key][test])
    threshold = alarm_threshold(clean_scores)
    caught = [{"pictures": "Clean (false alarms)", "bits_per_colour_value": "all",
               "flagged": float(np.mean(clean_scores > threshold)), "pooled_auc": "", "above_own_cover": ""}]
    for method in data.methods():
        label = method if method in TEAM else method + " (not trained on)"
        for rate in (*RATES, "all"):
            used = RATES if rate == "all" else (rate,)
            scores = np.concatenate([stego_scores[method, r] for r in used])
            covers = np.tile(clean_scores, len(used))
            caught.append({"pictures": label, "bits_per_colour_value": rate,
                           "flagged": float(np.mean(scores > threshold)), "pooled_auc": _auc(clean_scores, scores),
                           "above_own_cover": above_own_cover(covers, scores)})
    model, choice = tuned_ensemble(*_team_training_set(data, np.ones(len(data.names), bool)), rng, groups=photos)
    for row in choice:
        row["chosen_in_the_5_folds"] = chosen.count(row["features_per_learner"])
        row["chosen_for_the_final_detector"] = row["features_per_learner"] == model.subspaces.shape[1]
    return FinalResult(model, threshold, folds, fold_models, clean_scores, stego_scores, caught, choice)


def final_by_photo(data: Data, final: FinalResult) -> list[dict]:
    """The final detector's cross-validated false alarms and catches photo by photo (team pictures at
    all three sizes), with the average scores and how often a stego tile beats its own clean tile."""
    import steganalysis

    photos = np.array(data.photos)
    groups = [(p, photos == p) for p in steganalysis.PHOTOS if (photos == p).any()]
    rows = []
    for photo, tiles in groups + [("All photos", np.ones(len(photos), bool))]:
        c = final.clean_scores[tiles]
        row = {"photo": photo, "tiles": int(tiles.sum()), "clean_flagged": float(np.mean(c > final.threshold))}
        for method in TEAM:
            s = np.concatenate([final.stego_scores[method, r][tiles] for r in RATES])
            row[SHORT[method] + "_flagged"] = float(np.mean(s > final.threshold))
        row["clean_mean_score"] = float(c.mean())
        for method in TEAM:
            s = np.concatenate([final.stego_scores[method, r][tiles] for r in RATES])
            row[SHORT[method] + "_mean_score"] = float(s.mean())
            row[SHORT[method] + "_above_own_cover"] = above_own_cover(np.tile(c, len(RATES)), s)
        rows.append(row)
    return rows


def picture_tiles(pixels: np.ndarray) -> list[np.ndarray]:
    """The 128 x 128 tiles of a grid centred on the centre 512 x 512 (at most) of a picture. A picture
    smaller than 128 in either direction is one piece on its own (not calibrated)."""
    a = _centre(pixels)
    rows, columns = a.shape[0] // TILE, a.shape[1] // TILE
    if rows == 0 or columns == 0:
        return [a]
    top, left = (a.shape[0] - rows * TILE) // 2, (a.shape[1] - columns * TILE) // 2
    return [a[top + r * TILE:top + (r + 1) * TILE, left + c * TILE:left + (c + 1) * TILE]
            for r in range(rows) for c in range(columns)]


def picture_score(model: Ensemble, pixels: np.ndarray) -> float:
    """Median vote share over the picture's 128 x 128 tiles (see picture_tiles)."""
    return float(np.median(model.score(np.array([spam_features(t) for t in picture_tiles(pixels)]))))


def size_check(data: Data, final: FinalResult, rng: np.random.Generator) -> list[dict]:
    """The threshold was set on 128 x 128 tiles. Bigger pictures: crops of 256 x 256 and 512 x 512 of
    every photo, clean and with the team's method (flips and safe ±1 at each size), scored by the fold
    detector that never saw that photo, (a) as the median over their 128 x 128 tiles, the way
    detector_score does, and (b) all at once, as the first version of detector_score did."""
    import steganalysis

    fold_of_photo = dict(zip(data.photos, final.folds))
    team_tiles = np.concatenate([final.stego_scores[m, r] for m in TEAM for r in RATES])
    rows = [{"picture_side": TILE, "scoring": "one tile", "pictures": len(data.names),
             "photos": len(set(data.photos)), "false_alarms": float(np.mean(final.clean_scores > final.threshold)),
             **{SHORT[m] + "_caught": float(np.mean(np.concatenate([final.stego_scores[m, r] for r in RATES])
                                                    > final.threshold)) for m in TEAM},
             "clean_mean_distance_from_half": float(np.mean(np.abs(final.clean_scores - 0.5))),
             "team_mean_distance_from_half": float(np.mean(np.abs(team_tiles - 0.5)))}]
    for side, limit in CROPS.items():
        crops = experiment_tiles(limit, side)
        scores = {how: {kind: [] for kind in ("clean", *TEAM)} for how in ("median of 128 x 128 tiles", "whole crop")}
        for name, crop in crops.items():
            model = final.fold_models[fold_of_photo[steganalysis.photo_of(name)]]
            pictures = [("clean", crop)] + [(m, hide(m, crop, message_size(crop, r), rng)) for m in TEAM for r in RATES]
            for kind, picture in pictures:
                scores["median of 128 x 128 tiles"][kind].append(picture_score(model, picture))
                scores["whole crop"][kind].append(float(model.score(spam_features(picture))[0]))
        for how, found in scores.items():
            clean, team = np.array(found["clean"]), np.array(found[TEAM_FLIPS] + found[TEAM_SAFE])
            rows.append({"picture_side": side, "scoring": how, "pictures": len(crops),
                         "photos": len({steganalysis.photo_of(n) for n in crops}),
                         "false_alarms": float(np.mean(clean > final.threshold)),
                         **{SHORT[m] + "_caught": float(np.mean(np.array(found[m]) > final.threshold)) for m in TEAM},
                         "clean_mean_distance_from_half": float(np.mean(np.abs(clean - 0.5))),
                         "team_mean_distance_from_half": float(np.mean(np.abs(team - 0.5)))})
    return rows


def save_detector(model: Ensemble, threshold: float, caught: list[dict], path: Path = DETECTOR_FILE,
                  sizes: list[dict] | None = None, worst_photo: float = float("nan")) -> Path:
    """Save the detector, its threshold, its cross-validated catch rates and false alarms: by picture
    side (rows of size_check scored the way detector_score scores) and the highest share of one photo."""
    path = Path(path)
    path.parent.mkdir(exist_ok=True)
    sizes = [r for r in sizes or [] if r["scoring"] in ("one tile", "median of 128 x 128 tiles")]
    np.savez_compressed(path, mean=model.mean, scale=model.scale, subspaces=model.subspaces.astype(np.int16),
                        weights=model.weights, thresholds=model.thresholds, oob_error=model.oob_error,
                        alarm_threshold=threshold, spam_t=T,
                        caught_pictures=np.array([f"{r['pictures']} @ {r['bits_per_colour_value']}" for r in caught]),
                        caught_share=np.array([r["flagged"] for r in caught], float),
                        size_sides=np.array([r["picture_side"] for r in sizes], int),
                        size_false_alarms=np.array([r["false_alarms"] for r in sizes], float),
                        size_pictures=np.array([r["pictures"] for r in sizes], int),
                        size_photos=np.array([r["photos"] for r in sizes], int),
                        worst_photo_false_alarms=worst_photo)
    _LOADED.pop(path, None)
    return path


@dataclass
class Detector:
    model: Ensemble
    threshold: float                    # flags at most 5% of clean 128 x 128 photo tiles in cross-validation
    caught: dict[str, float]            # cross-validated share flagged, "<pictures> @ <bits per value>"
    sizes: dict[int, tuple[float, int, int]] = field(default_factory=dict)   # side -> (false alarms, pictures, photos)
    worst_photo: float = float("nan")   # highest share of one photo's clean tiles flagged

    def score(self, pixels: np.ndarray) -> float:
        return picture_score(self.model, pixels)


_LOADED: dict[Path, Detector] = {}


def load_detector(path: Path = DETECTOR_FILE) -> Detector:
    """The saved final detector (python ml_steganalysis.py makes results/ml_detector.npz)."""
    path = Path(path)
    if path not in _LOADED:
        if not path.exists():
            raise FileNotFoundError(f"{path.name} not found: run python ml_steganalysis.py first")
        with np.load(path) as saved:
            if int(saved["spam_t"]) != T:
                raise ValueError("the saved detector uses different SPAM features")
            model = Ensemble(saved["mean"], saved["scale"], saved["subspaces"].astype(np.int64), saved["weights"],
                             saved["thresholds"], float(saved["oob_error"]))
            caught = dict(zip(saved["caught_pictures"].tolist(), saved["caught_share"].tolist()))
            sizes = {}
            if "size_pictures" in saved:
                sizes = {int(side): (float(share), int(pictures), int(photos)) for side, share, pictures, photos in
                         zip(saved["size_sides"], saved["size_false_alarms"], saved["size_pictures"], saved["size_photos"])}
            worst = float(saved["worst_photo_false_alarms"]) if "worst_photo_false_alarms" in saved else float("nan")
            _LOADED[path] = Detector(model, float(saved["alarm_threshold"]), caught, sizes, worst)
    return _LOADED[path]


def _centre(pixels: np.ndarray) -> np.ndarray:
    a = np.asarray(pixels)
    if a.dtype != np.uint8 or a.ndim not in (2, 3) or (a.ndim == 3 and a.shape[2] not in (1, 3, 4)):
        raise ValueError("expected an H x W x 3 picture of 8-bit values")
    if a.shape[0] < MIN_SIDE or a.shape[1] < MIN_SIDE:
        raise ValueError(f"the picture must be at least {MIN_SIDE} x {MIN_SIDE}")
    top, left = max(0, (a.shape[0] - MAX_SIDE) // 2), max(0, (a.shape[1] - MAX_SIDE) // 2)
    return a[top:top + MAX_SIDE, left:left + MAX_SIDE]


def detector_score(pixels: np.ndarray, path: Path = DETECTOR_FILE) -> float:
    """Vote share (0 to 1) of the saved detector for "this picture comes from the team's method".

    Works on any H x W x 3 uint8 picture of at least 16 x 16 (also grey or with transparency). The
    score is the median over the 128 x 128 tiles inside the picture's centre 512 x 512, so a picture
    is judged like the tiles the threshold was set on; a picture smaller than 128 x 128 is scored
    whole, which was never calibrated. Above load_detector().threshold it flagged 5% of clean
    128 x 128 photo tiles in cross-validation, but far more for some photos (see verdict)."""
    return load_detector(path).score(pixels)


def verdict(pixels: np.ndarray, path: Path = DETECTOR_FILE) -> dict:
    """The score with what it means, for one picture (the Testing tab)."""
    detector = load_detector(path)
    tiles = picture_tiles(pixels)
    score = picture_score(detector.model, pixels)
    tiled = tiles[0].shape[0] == TILE and tiles[0].shape[1] == TILE
    side = min(_centre(pixels).shape[0] // TILE, _centre(pixels).shape[1] // TILE) * TILE if tiled else 0
    measured = [s for s in detector.sizes if s <= side]
    calibrated_side = max(measured) if measured else None
    share, pictures, photos = detector.sizes[calibrated_side] if calibrated_side else (None, 0, 0)
    return {"score": round(score, 3), "threshold": round(detector.threshold, 3), "flagged": score > detector.threshold,
            "scored_on": (f"median of {len(tiles)} tile(s) of {TILE} x {TILE}" if tiled else
                          f"the whole picture (smaller than {TILE} x {TILE}: not calibrated)"),
            "false_alarms_in_tests": None if share is None else round(share, 3),
            "false_alarms_measured_on": (None if share is None else
                                         f"{round(share * pictures)} of {pictures} clean {calibrated_side} x "
                                         f"{calibrated_side} pictures from {photos} photos, each scored by a "
                                         f"detector that never saw its photo"),
            "false_alarms_worst_photo": (None if np.isnan(detector.worst_photo) else round(detector.worst_photo, 3)),
            "caught_in_tests": {method: (None if detector.caught.get(f"{method} @ all") is None else
                                         round(detector.caught[f"{method} @ all"], 3)) for method in TEAM},
            "note": "The score depends mostly on the kind of picture, not on hidden data: a hint, not proof."}


def gallery_check(detector: Detector, rng: np.random.Generator, rate: float = 0.20) -> list[dict]:
    """Cover-source mismatch: the detector learned from photos; the website's gallery holds other
    photos (Unsplash). Score its 10 pictures clean and with the team's method (as detector_score does)."""
    import steganalysis

    rows = []
    for name, pixels in steganalysis.gallery_pictures().items():
        size = message_size(pixels, rate)
        row = {"gallery_picture": name, "clean": detector.score(pixels)}
        for method in TEAM:
            row[method] = detector.score(hide(method, pixels, size, rng))
        rows.append(row)
    return rows


# ============================================================================= chart

def chart(summary: list[dict]):
    import matplotlib.pyplot as plt

    import charts

    figure, panels = plt.subplots(1, len(METHODS), figsize=(14, 4.9), dpi=160, sharey=True)
    figure.patch.set_facecolor(charts.SURFACE)
    figure.suptitle("Against flips the classic WS detector wins; against ±1 only machine learning sees anything, and weakly",
                    x=0.015, y=0.98, ha="left", va="top", fontsize=12.5, fontweight="bold", color=charts.INK)
    figure.text(0.015, 0.905, f"Detection AUC on 225 photo tiles of 128 x 128, 5-fold cross-validation by photo. "
                f"Line = mean of {summary[0]['runs']} runs (new messages and classifier draws each run), "
                "band = lowest to highest run; 0.5 = guessing, 1.0 = always caught", ha="left", va="top",
                fontsize=9.5, color=charts.INK_SECONDARY)
    for axes, method in zip(panels, METHODS):
        axes.set_facecolor(charts.SURFACE)
        for side in ("top", "right"):
            axes.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            axes.spines[side].set_color(charts.AXIS)
        axes.grid(axis="y", color=charts.GRID, linewidth=0.8)
        axes.set_axisbelow(True)
        axes.tick_params(colors=charts.INK_MUTED, labelsize=9, length=0)
        points = [r for r in summary if r["method"] == method]
        x = [r["bits_per_colour_value"] for r in points]
        for key, colour, label in (("ml_auc", charts.BLUE, "Machine learning (SPAM + FLD ensemble), new photos"),
                                   ("ws_auc", charts.ORANGE, "WS, the best classic detector")):
            axes.fill_between(x, [r[key + "_low"] for r in points], [r[key + "_high"] for r in points], color=colour,
                              alpha=0.15, linewidth=0)
            charts.line(axes, x, [r[key + "_mean"] for r in points], colour, label)
        lab = charts.line(axes, x, [r["ml_auc_tile_split_leak_mean"] for r in points], charts.BLUE,
                          "Machine learning, test tiles cut from the training photos (a leak)", markers=False)[0]
        lab.set_linestyle((0, (3, 2)))
        lab.set_linewidth(1.4)
        axes.set_xscale("log")
        axes.set_xticks(RATES, [f"{r:g}" for r in RATES])
        axes.minorticks_off()
        axes.set_ylim(0.4, 1.02)
        axes.axhline(0.5, color=charts.AXIS, linewidth=0.8)
        axes.set_title(method, fontsize=10.5, color=charts.INK, loc="left")
        axes.set_xlabel("Hidden bits per colour value", fontsize=9, color=charts.INK_SECONDARY)
    panels[0].set_ylabel("Detection AUC", fontsize=9.5, color=charts.INK_SECONDARY)
    handles, labels = panels[0].get_legend_handles_labels()
    box = figure.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.0), ncol=3, frameon=False,
                        fontsize=9.5, handlelength=1.6)
    for text in box.get_texts():
        text.set_color(charts.INK_SECONDARY)
    figure.subplots_adjust(top=0.79, left=0.06, right=0.99, bottom=0.23, wspace=0.08)
    return charts.save(figure, common.RESULTS / "ml_detection.png")


# ============================================================================== main

def _table(name: str, title: str, rows: list[dict]) -> None:
    common.write_table(name, _rounded(rows))
    common.print_table(title, _rounded(rows))


def main() -> dict[str, list[dict]]:
    """Run everything; returns the tables at full precision (the CSV files are rounded to 3 decimals)."""
    import time

    start = time.time()
    rng = np.random.default_rng(SEED)
    tiles = experiment_tiles()
    photos = len({name.split("-")[0] for name in tiles})
    print(f"Machine-learning steganalysis: {len(tiles)} tiles of {TILE} x {TILE} from {photos} photos, "
          f"{len(METHODS)} methods, {', '.join(f'{r:g}' for r in RATES)} hidden bits per colour value.")
    data = build_data(tiles, rng)
    print(f"  SPAM features of {len(tiles) * (1 + len(METHODS) * len(RATES))} pictures ({time.time() - start:.0f} s)")
    out = {}

    out["ml_detection"], out["ml_transfer"], out_of_fold = cross_validate(data, rng)
    _table("ml_detection", "Machine learning (SPAM + FLD ensemble) against WS, 5-fold cross-validation by photo "
           "(main run)", out["ml_detection"])
    _table("ml_transfer", "Detection AUC of a detector trained on one method, tested on each method", out["ml_transfer"])
    out["ml_significance"] = chance_check(data, out_of_fold, np.random.default_rng(SEED + 1))
    _table("ml_significance", "How far from guessing? Label swaps (chance level, p-value) and photo bootstrap "
           "(95% intervals)", out["ml_significance"])
    photo_rows = by_photo(data, out_of_fold)
    out["ml_features"] = moving_features(data)
    _table("ml_features", "Features that the hidden data moves most (0.2 bits per colour value)", out["ml_features"])

    heavy = build_data(tiles, rng, HEAVY_RATES, (RANDOM_LSB, LSB_MATCHING), cap=False)
    out["ml_heavy_messages"], _, heavy_out_of_fold = cross_validate(heavy, rng)
    _table("ml_heavy_messages", "Check: heavy messages that the team's method cannot hold", out["ml_heavy_messages"])
    out["ml_by_photo"] = photo_rows + by_photo(heavy, heavy_out_of_fold, 1.0)
    _table("ml_by_photo", "By photo (cross-validated scores): AUC within the photo against one threshold for all "
           "photos", out["ml_by_photo"])
    print(f"  ({time.time() - start:.0f} s)")

    final = final_detector(data, rng)
    out["ml_subspace"], out["ml_final_detector"] = final.choice, final.caught
    _table("ml_subspace", "Final detector: features per learner, chosen by inner cross-validation by photo",
           final.choice)
    _table("ml_final_detector", f"Final detector, cross-validated by photo: share flagged above the 5% threshold "
           f"(vote share > {final.threshold:.3f})", final.caught)
    out["ml_final_by_photo"] = final_by_photo(data, final)
    _table("ml_final_by_photo", "Final detector, photo by photo (cross-validated, team pictures at all sizes)",
           out["ml_final_by_photo"])
    out["ml_final_sizes"] = size_check(data, final, rng)
    _table("ml_final_sizes", "Final detector on bigger pictures of photos it never saw (threshold set on 128 x 128 "
           "tiles)", out["ml_final_sizes"])
    worst = max(r["clean_flagged"] for r in out["ml_final_by_photo"] if r["photo"] != "All photos")
    path = save_detector(final.model, final.threshold, final.caught, sizes=out["ml_final_sizes"], worst_photo=worst)
    print(f"\nDetector saved: {path.name} ({path.stat().st_size // 1024} KB, {final.model.subspaces.shape[1]} features "
          f"per learner, threshold {final.threshold:.3f}) ({time.time() - start:.0f} s)")

    out["ml_gallery"] = gallery_check(load_detector(path), rng)
    if out["ml_gallery"]:
        _table("ml_gallery", f"Final detector on the website's gallery pictures, 0.2 bits per colour value "
               f"(flagged above {final.threshold:.3f})", out["ml_gallery"])

    out["ml_runs"] = repeat_runs(tiles, out["ml_detection"])
    _table("ml_runs", f"The main experiment in {len(RUN_SEEDS)} runs (seeds {', '.join(map(str, RUN_SEEDS))}): "
           "mean, lowest and highest", out["ml_runs"])
    out["ml_spam_variant"] = spam_variant(tiles, out["ml_detection"])
    _table("ml_spam_variant", "SPAM as conditional probabilities (the paper) against joint probabilities, same "
           "pictures and classifier draws", out["ml_spam_variant"])
    print("\nChart:", chart(out["ml_runs"]).name)
    print(f'All tables, the chart and the detector are in the "results" folder ({time.time() - start:.0f} s).')
    return out


if __name__ == "__main__":
    main()
