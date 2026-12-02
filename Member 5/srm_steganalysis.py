"""Rich-model steganalysis: a reduced spatial rich model (SRM-lite), and one fair benchmark of every
picture detector on photos it never saw.

ml_steganalysis.py describes a picture with SPAM (686 numbers: how the difference between
neighbouring values follows the two before it). Research moved on from SPAM to "rich models"
(Fridrich and Kodovsky, "Rich models for steganalysis of digital images", IEEE Transactions on
Information Forensics and Security, 2012): instead of one kind of difference, use MANY ways of
predicting a value from its neighbours, keep what the prediction misses (the "noise residual",
where hidden data lives) and count how the residuals of 4 neighbouring values occur together.
The full spatial rich model (SRM) has 34,671 features from 39 submodels. This script builds a
documented subset in numpy, "SRM-lite", and asks one question: on the SAME tiles, stego pictures,
photo folds and seeds as ml_steganalysis.py, does it beat SPAM, the classic WS detector, the best
classic detector and the fusion of the 7 classic detector scores?

SRM-lite features (4,290). Each value x[i, j] is predicted from its neighbours; the residual is
prediction minus value, always computed on the same inner part of the picture (2 values in from
every edge), so every residual of a position uses only real neighbours:
  1st order     x[i, j+1] - x[i, j]                                        centre coefficient c = 1
  2nd order     x[i, j-1] + x[i, j+1] - 2 x[i, j]                          c = 2
  3rd order     x[i, j-1] - 3 x[i, j] + 3 x[i, j+1] - x[i, j+2]             c = 3
  SQUARE 3x3    [[-1, 2, -1], [2, -4, 2], [-1, 2, -1]] (Ker and Boehme's KB predictor)   c = 4
  EDGE 3x3      the top half of SQUARE: [[-1, 2, -1], [2, -4, 2], [0, 0, 0]], in 4 orientations
                (up, down, left, right)                                    c = 4
The 1st, 2nd and 3rd order residuals are taken horizontally (as written) and vertically (the same
on the turned picture). Each residual is divided by q = c (multiplier 1) or q = 2c (multiplier 2),
rounded (halves away from zero) and cut to -T..T with T = 2, so it takes 5 values. Then the
4-D co-occurrence counts how often 4 neighbouring residuals take each of the 5^4 = 625 value
combinations, along the residual's own direction (horizontal residuals along rows, vertical ones
along columns, added together). Two kinds of submodel, as in the paper:
  spam     one residual. Sign symmetry (a combination and its negative count together: the
           picture 255 - x is as natural as x) and direction symmetry (a combination and its
           reverse count together) leave 169 of the 625 numbers.
  minmax   the minimum and the maximum of several residuals at each position: of the horizontal and
           vertical 1st, 2nd or 3rd order residuals, or of the 4 EDGE orientations. Non-linear
           residuals catch changes along edges. Both are scanned along rows and along columns;
           min and max are merged as C_min(d) + C_max(-d) and direction symmetry (a combination and
           its reverse) is applied: 325. For the 1st and 3rd order this is only ONE corner pair
           (right and down) of the paper's minmax24, which adds the other three corners; so these two
           submodels change a little when the picture is mirrored (turning it about the diagonal,
           or taking 255 - x, changes nothing).
For each multiplier (q = c and q = 2c):
  1st, 2nd, 3rd order spam    3 x 169 =   507
  1st, 2nd, 3rd order minmax  3 x 325 =   975
  SQUARE 3x3 spam             1 x 169 =   169   (scanned along rows and along columns)
  EDGE 3x3 spam               1 x 169 =   169   (up and down along rows, left and right along columns)
  EDGE 3x3 minmax             1 x 325 =   325
                                          2,145, so 4,290 features for the two multipliers.
Each submodel is divided by its total count (a joint probability, as the SRM does). Like SPAM,
each colour channel is measured on its own and the channels are averaged; a black-and-white
picture has one channel. Left out from the full SRM: the 5x5 kernels, the q = 1.5c quantisation,
the many other minmax groupings (diagonal residuals, pairs of 1st order residuals on one side) and
the scans across the residual's direction.

Classifier: the FLD ensemble of ml_steganalysis.py (Kodovsky, Fridrich and Holub, "Ensemble
classifiers for steganalysis of digital media", IEEE TIFS 2012), unchanged: 51 Fisher linear
discriminants, each on a random subset of features and a bootstrap of the training pictures (a
clean tile and its stego version always drawn together), majority vote. Subspace: 300 of the 4,290
features per learner (SPAM: 200 of 686), so that 51 x 300 draws see every feature about 3.6 times.
It was fixed in advance and is kept, because choosing it again now would be tuning on the test
photos. It is already too many for the data: a bootstrap of the 180 clean training tiles of a fold
holds only about 114 different tiles (180 x (1 - (1 - 1/180)^180)), so a learner sees about 228
different rows (about 170 in the inner cross-validation below) for 300 features. Its within-class
scatter cannot be inverted, and the Fisher direction exists only thanks to the 1% ridge. This is
one reason the learned numbers here are pessimistic. A check with 150 and 600 (main run only, AUC
only) is saved, NOT used to choose.

Benchmark: exactly the tiles (225 tiles of 128 x 128 from 15 photos), the four hiding methods, the
three rates (0.05, 0.1 and 0.2 hidden bits per colour value), the 5 photo folds and the run seeds
of ml_steganalysis.py, with its own functions (experiment_tiles, message_size, hide, photo_folds),
so the stego tiles are the very same pictures (a test checks this). Every detector is tested on
the photos of one fold after learning, or choosing, on the other 12 photos only:
  SRM-lite ensemble     this script.
  SPAM ensemble         ml_steganalysis.spam_features with the same ensemble (200 per learner).
  WS                    detect.ws_estimate, nothing learned (Fridrich and Goljan 2004; Ker and
                        Boehme 2008).
  Best classic          the one of the 7 classic detectors (chi-square, RS, SPA, WS, HCF-COM,
                        adjacency HCF-COM, ALE) with the highest AUC on the TRAINING photos,
                        chosen again in every fold (picking it on the test photos would flatter it).
  Fusion of 7 classic   fusion_steganalysis.FisherDiscriminant on the 7 classic scores.
Measures, for each detector, method and rate (AUC and P_E averaged over the 5 folds; caught and
false alarms pooled over all tiles; then the mean of the runs, with the lowest and highest run):
  AUC                   chance that a random stego tile scores higher than a random clean one.
  P_E                   (false-alarm rate + miss rate) / 2 at the best threshold chosen on the test
                        tiles; with about 45 tiles of each kind per fold, a detector without any
                        signal gets 0.43 to 0.47, not 0.5 ("chance P_E": scores of each clean/stego
                        pair swapped at random 1000 times, main run).
  Caught at 5%          share of stego tiles above a threshold set on the TRAINING photos to flag
                        5% of their clean tiles, and the share of clean TEST tiles that it really
                        flags (false alarms; compare the two, as a detector catches about its own
                        false-alarm rate by luck). How the threshold is set on the training photos:
                          WS, best classic   on their clean scores (nothing, or one choice, learned).
                          the two ensembles  a 4,290- or 686-feature ensemble scores the photos it
                                             learned from far too well, so an inner
                                             cross-validation is used: each of the other 4 folds
                                             is scored by an ensemble trained on the remaining 3.
                                             These inner ensembles are weaker than the final one
                                             and their vote shares move from photo to photo, so
                                             the SRM-lite threshold needs 42 to 51 of the 51 votes
                                             (main run); at 51 of 51, reached in one fold in 6 of
                                             the 12 cases, nothing can be flagged. The catch rate
                                             is therefore an underestimate.
                          fusion             on the final model's own scores of its clean training
                                             tiles. A Fisher score has no common scale from one fit
                                             to the next (the weights shrink as 1 / number of
                                             rows), so a threshold cannot move between fits; with
                                             7 features and about 360 rows the fit barely flatters
                                             its own training photos, and the false alarms on the
                                             test photos show how much it does.
                        For comparison only, the share caught with the threshold set on the clean
                        TEST tiles of each fold (a point of the ROC curve, an upper bound that is not
                        usable in practice). The thresholds of the main run are saved per fold.
The question "does the rich model beat SPAM, WS, the best classic detector and the fusion?" is
answered with the paired difference of AUC (the same tiles in every run) and a photo bootstrap of
the pooled AUC difference (Efron, 1979; 20,000 draws of the 15 photos with replacement, main run;
with 2,000 draws the ends of the interval still moved by up to 0.01 from one bootstrap seed to the
next, enough to flip a verdict). "better" needs every run AND the 95% bootstrap interval on the
same side of 0; when every run agrees but the end of the interval is within 0.005 of 0 the answer
is "borderline". The whole experiment runs with 3 of
the 5 seeds of ml_steganalysis.py (686, 1, 2): every run makes 2,700 stego pictures (the 225 clean
tiles are measured once) and measures them with three feature sets, and 5 runs would take more
than 5 minutes.

Run from the "Member 5" folder:
    python srm_steganalysis.py
Tables and a chart are saved in the "results" folder (about four minutes).
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass

import numpy as np

import common
import ml_steganalysis as ml

T = 2                                  # residuals cut to -T..T
BINS = 2 * T + 1                       # 5 values
CODES = BINS ** 4                      # 625 combinations of 4 neighbouring residuals
MULTIPLIERS = (1, 2)                   # q = c and q = 2c
MARGIN = 2                             # residuals are computed 2 values in from every edge
SPAM, MINMAX = "spam", "minmax"
# name, residual family, centre coefficient c, kind (in the order of the feature vector, for each multiplier)
SUBMODELS = (("1st order spam", "1st", 1, SPAM), ("1st order minmax", "1st", 1, MINMAX),
             ("2nd order spam", "2nd", 2, SPAM), ("2nd order minmax", "2nd", 2, MINMAX),
             ("3rd order spam", "3rd", 3, SPAM), ("3rd order minmax", "3rd", 3, MINMAX),
             ("SQUARE 3x3 spam", "square", 4, SPAM),
             ("EDGE 3x3 spam", "edge", 4, SPAM), ("EDGE 3x3 minmax", "edge", 4, MINMAX))
SRM_SUBSPACE = 300                     # features per learner (4,290 in all)
SUBSPACE_CHECK = (150, 300, 600)       # shown, not used to choose
RUN_SEEDS = ml.RUN_SEEDS[:3]           # (686, 1, 2): 3 of ml_steganalysis's 5 runs, to stay under 5 minutes
FALSE_ALARMS = 0.05
SWAPS = 1000                           # label swaps for the chance P_E
BOOTSTRAPS = 20000                     # photo bootstrap (with 2,000 the interval's ends moved by up to 0.01 with the seed)
BORDERLINE = 0.005                     # an interval's end this close to 0 is called "borderline"
SRM, SPAM_ML, WS, BEST, FUSION = ("SRM-lite ensemble", "SPAM ensemble", "WS", "Best classic (chosen on training photos)",
                                  "Fusion of 7 classic")
DETECTORS = (SRM, SPAM_ML, WS, BEST, FUSION)


# =================================================================== symmetrisation

def _digits() -> np.ndarray:
    """The 625 combinations (d1, d2, d3, d4), each digit 0..4 standing for the residual -2..2."""
    return np.array(list(itertools.product(range(BINS), repeat=4)))


def _code(digits: np.ndarray) -> np.ndarray:
    return digits @ (BINS ** np.arange(3, -1, -1))


def symmetry_map(sign: bool) -> np.ndarray:
    """625 x k matrix that adds up the combinations that count as one: a combination and its reverse
    (direction symmetry) and, with sign=True, also its negative and its reversed negative. Each
    column is one group, in the order of its smallest code: 169 columns with sign, 325 without."""
    digits = _digits()
    group = [digits, digits[:, ::-1]]
    if sign:
        group += [2 * T - digits, (2 * T - digits)[:, ::-1]]
    smallest = np.min([_code(g) for g in group], axis=0)
    _, column = np.unique(smallest, return_inverse=True)
    out = np.zeros((CODES, column.max() + 1))
    out[np.arange(CODES), column] = 1.0
    return out


SIGN_AND_DIRECTION = symmetry_map(sign=True)          # 625 x 169
DIRECTION = symmetry_map(sign=False)                  # 625 x 325
NEGATIVE = _code(2 * T - _digits())                   # code of (-d1, -d2, -d3, -d4)
SIZE = {SPAM: SIGN_AND_DIRECTION.shape[1], MINMAX: DIRECTION.shape[1]}
FEATURES = len(MULTIPLIERS) * sum(SIZE[kind] for *_, kind in SUBMODELS)      # 4,290


# ====================================================================== residuals

def residuals(pixels: np.ndarray) -> dict[str, tuple[np.ndarray, ...]]:
    """The noise residuals (prediction minus value) of every position at least 2 values from the
    edge, per channel: shape (H - 4) x (W - 4) x channels.
    "1st", "2nd", "3rd": (horizontal, vertical); "square": (one residual,); "edge": (up, down, left, right)."""
    a = ml._channels(pixels).astype(np.int32)
    if a.shape[0] < 2 * MARGIN + 4 or a.shape[1] < 2 * MARGIN + 4:
        raise ValueError("SRM-lite needs a picture of at least 8 x 8")
    height, width = a.shape[:2]

    def at(di: int, dj: int) -> np.ndarray:                 # the neighbour (i + di, j + dj) of every position
        return a[MARGIN + di:height - MARGIN + di, MARGIN + dj:width - MARGIN + dj]

    x = at(0, 0)
    row_above = -at(-1, -1) + 2 * at(-1, 0) - at(-1, 1)
    row_below = -at(1, -1) + 2 * at(1, 0) - at(1, 1)
    column_left = -at(-1, -1) + 2 * at(0, -1) - at(1, -1)
    column_right = -at(-1, 1) + 2 * at(0, 1) - at(1, 1)
    across = 2 * at(0, -1) - 4 * x + 2 * at(0, 1)           # the middle row of the 3x3 kernels
    down = 2 * at(-1, 0) - 4 * x + 2 * at(1, 0)              # the middle column
    return {"1st": (at(0, 1) - x, at(1, 0) - x),
            "2nd": (at(0, -1) + at(0, 1) - 2 * x, at(-1, 0) + at(1, 0) - 2 * x),
            "3rd": (at(0, -1) - 3 * x + 3 * at(0, 1) - at(0, 2), at(-1, 0) - 3 * x + 3 * at(1, 0) - at(2, 0)),
            "square": (row_above + across + row_below,),
            "edge": (row_above + across, row_below + across, column_left + down, column_right + down)}


def quantise(residual: np.ndarray, q: int) -> np.ndarray:
    """round(residual / q), halves away from zero, cut to -T..T, as digits 0..2T."""
    magnitude = np.minimum((2 * np.abs(residual) + q) // (2 * q), T)
    return (np.sign(residual) * magnitude + T).astype(np.int16)


def _along_rows(digits: np.ndarray) -> np.ndarray:
    """Counts (channels x 625) of the combinations of 4 neighbouring residuals along each row."""
    channels = digits.shape[2]
    code = ((digits[:, :-3] * BINS + digits[:, 1:-2]) * BINS + digits[:, 2:-1]) * BINS + digits[:, 3:]
    shifted = code.astype(np.int64) + CODES * np.arange(channels)
    return np.bincount(shifted.reshape(-1), minlength=CODES * channels).reshape(channels, CODES).astype(float)


def _along_columns(digits: np.ndarray) -> np.ndarray:
    return _along_rows(digits.transpose(1, 0, 2))


def _probabilities(counts: np.ndarray) -> np.ndarray:
    return counts / counts.sum(axis=1, keepdims=True)


def _submodel(family: str, kind: str, found: dict, q: int) -> np.ndarray:
    """One submodel (channels x 169 or channels x 325)."""
    parts = found[family]
    if kind == SPAM:
        if family == "square":
            digits = quantise(parts[0], q)
            counts = _along_rows(digits) + _along_columns(digits)
        elif family == "edge":                     # up and down lie along rows, left and right along columns
            counts = sum(_along_rows(quantise(r, q)) for r in parts[:2]) + \
                     sum(_along_columns(quantise(r, q)) for r in parts[2:])
        else:
            counts = _along_rows(quantise(parts[0], q)) + _along_columns(quantise(parts[1], q))
        return _probabilities(counts) @ SIGN_AND_DIRECTION
    low, high = quantise(np.minimum.reduce(parts), q), quantise(np.maximum.reduce(parts), q)
    counts = _along_rows(low) + _along_columns(low) + (_along_rows(high) + _along_columns(high))[:, NEGATIVE]
    return _probabilities(counts) @ DIRECTION


def srm_features(pixels: np.ndarray) -> np.ndarray:
    """The 4,290 SRM-lite features of a picture (H x W x 3, H x W x 4 or H x W, at least 8 x 8): for
    each multiplier (1, then 2), the submodels in the order of SUBMODELS, averaged over the channels."""
    found = residuals(pixels)
    parts = [_submodel(family, kind, found, c * m) for m in MULTIPLIERS for _, family, c, kind in SUBMODELS]
    return np.concatenate(parts, axis=1).mean(axis=0)


def submodel_table() -> list[dict]:
    """The exact submodels and their feature count."""
    rows, start = [], 0
    for m in MULTIPLIERS:
        for name, _, c, kind in SUBMODELS:
            rows.append({"submodel": name, "centre_coefficient_c": c, "q": c * m, "kind": kind,
                         "features": SIZE[kind], "first_feature": start})
            start += SIZE[kind]
    rows.append({"submodel": "Total (SRM-lite)", "centre_coefficient_c": "", "q": "", "kind": "",
                 "features": start, "first_feature": ""})
    return rows


# ====================================================================== pictures

FEATURE_SETS = ("srm", "spam", "classic")


def _measure(kind: str, pixels: np.ndarray) -> np.ndarray:
    import fusion_steganalysis

    if kind == "srm":
        return srm_features(pixels)
    if kind == "spam":
        return ml.spam_features(pixels)
    return fusion_steganalysis.features(pixels)          # the 7 classic scores; column 3 is WS


@dataclass
class Bench:
    names: list[str]
    photos: list[str]
    clean: dict[str, np.ndarray]                                # feature set -> (n, d)
    stego: dict[tuple[str, str, float], np.ndarray]             # (feature set, method, rate) -> (n, d)

    def methods(self) -> list[str]:
        return [m for m in ml.METHODS if any(key[1] == m for key in self.stego)]

    def rates(self) -> list[float]:
        return sorted({key[2] for key in self.stego})


def clean_features(tiles: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    return {kind: np.array([_measure(kind, tiles[n]) for n in tiles]) for kind in FEATURE_SETS}


def build_bench(tiles: dict[str, np.ndarray], rng: np.random.Generator, rates=ml.RATES, methods=ml.METHODS,
                clean: dict | None = None) -> Bench:
    """The stego tiles of ml_steganalysis.build_data, made in exactly the same order with the same
    generator (so the same seed gives the very same pictures), measured with all three feature sets."""
    import steganalysis

    names = list(tiles)
    stego = {}
    for rate in rates:
        sizes = [ml.message_size(tiles[n], rate) for n in names]
        for method in methods:
            made = [ml.hide(method, tiles[n], int(size), rng) for n, size in zip(names, sizes)]
            for kind in FEATURE_SETS:
                stego[kind, method, rate] = np.array([_measure(kind, p) for p in made])
    return Bench(names, [steganalysis.photo_of(n) for n in names], clean or clean_features(tiles), stego)


# ===================================================================== evaluation

@dataclass
class Scores:
    clean: np.ndarray            # out-of-fold score of every clean tile
    stego: np.ndarray            # out-of-fold score of every stego tile (row i made from clean tile i)
    thresholds: np.ndarray       # per fold: flags 5% of the clean tiles of the TRAINING photos
    picked: list[str] | None = None


def learned(fit, clean: np.ndarray, stego: np.ndarray, folds: np.ndarray, inner: bool = True) -> Scores:
    """Out-of-fold scores of a detector that learns: fit(clean rows, stego rows) returns a scoring
    function. The threshold of fold f never uses a test photo:
      inner=True   set on the other folds' clean tiles, each scored by a detector trained without
                   that fold and without fold f (inner cross-validation by photo), so no tile is
                   scored by a detector that learned from it. Only for scores on a fixed scale
                   (the ensemble's vote share, 0 to 1).
      inner=False  set on the final detector's own scores of its clean training tiles: for a score
                   whose scale changes from one fit to the next (a Fisher discriminant)."""
    count = int(folds.max()) + 1
    pair = {}
    if inner:
        for f, g in itertools.combinations(range(count), 2):
            keep = (folds != f) & (folds != g)
            pair[f, g] = pair[g, f] = fit(clean[keep], stego[keep])
    out = Scores(np.empty(len(clean)), np.empty(len(stego)), np.empty(count))
    for f in range(count):
        train, test = folds != f, folds == f
        model = fit(clean[train], stego[train])
        out.clean[test], out.stego[test] = model(clean[test]), model(stego[test])
        reference = (np.concatenate([pair[f, g](clean[folds == g]) for g in range(count) if g != f]) if inner
                     else model(clean[train]))
        out.thresholds[f] = ml.alarm_threshold(reference, FALSE_ALARMS)
    return out


def fixed(clean: np.ndarray, stego: np.ndarray, folds: np.ndarray) -> Scores:
    """A detector that learns nothing (one score per tile); thresholds from the training photos."""
    count = int(folds.max()) + 1
    thresholds = np.array([ml.alarm_threshold(clean[folds != f], FALSE_ALARMS) for f in range(count)])
    return Scores(clean.astype(float), stego.astype(float), thresholds)


def best_classic(clean: np.ndarray, stego: np.ndarray, folds: np.ndarray) -> Scores:
    """In each fold, the classic detector (column of the 7 scores) with the highest AUC on the
    training photos, scored on the test photos."""
    import fusion_steganalysis

    count = int(folds.max()) + 1
    out = Scores(np.empty(len(clean)), np.empty(len(stego)), np.empty(count), [])
    for f in range(count):
        train, test = folds != f, folds == f
        k = int(np.argmax([ml._auc(clean[train, j], stego[train, j]) for j in range(clean.shape[1])]))
        out.clean[test], out.stego[test] = clean[test, k], stego[test, k]
        out.thresholds[f] = ml.alarm_threshold(clean[train, k], FALSE_ALARMS)
        out.picked.append(fusion_steganalysis.DETECTORS[k])
    return out


def measures(scores: Scores, folds: np.ndarray) -> dict:
    """AUC and P_E (each the mean over the folds), share caught and false alarms at the training threshold."""
    count = int(folds.max()) + 1
    tests = [folds == f for f in range(count)]
    threshold = scores.thresholds[folds]
    return {"auc": float(np.mean([ml._auc(scores.clean[t], scores.stego[t]) for t in tests])),
            "p_e": float(np.mean([ml.p_error(scores.clean[t], scores.stego[t]) for t in tests])),
            "caught_5pct": float(np.mean(scores.stego > threshold)),
            "false_alarms_5pct": float(np.mean(scores.clean > threshold)),
            "caught_5pct_test_threshold": float(np.mean([np.mean(scores.stego[t] > ml.alarm_threshold(scores.clean[t]))
                                                         for t in tests]))}


def chance_p_e(scores: Scores, folds: np.ndarray, rng: np.random.Generator, swaps: int = SWAPS) -> float:
    """Fold-averaged P_E when the clean and stego score of each pair are swapped at random: what a
    detector without any signal gets on these folds."""
    swap = rng.random((swaps, len(scores.clean))) < 0.5
    null_clean = np.where(swap, scores.stego, scores.clean)
    null_stego = np.where(swap, scores.clean, scores.stego)
    count = int(folds.max()) + 1
    return float(np.mean([ml.p_errors(null_clean[:, folds == f], null_stego[:, folds == f]) for f in range(count)]))


def _ensemble(rng: np.random.Generator, d_sub: int):
    return lambda clean, stego: ml.train_ensemble(clean, stego, rng=rng, d_sub=d_sub).score


def _fusion(clean: np.ndarray, stego: np.ndarray):
    import fusion_steganalysis

    return fusion_steganalysis.FisherDiscriminant().fit(clean, stego).score


def evaluate(bench: Bench, rng: np.random.Generator, subspace: int = SRM_SUBSPACE) -> tuple[list[dict], dict]:
    """Every detector on every (method, rate), cross-validated by photo with ml_steganalysis's folds.
    Returns one row per (rate, method, detector) and the scores: (rate, method, detector) -> Scores."""
    folds = ml.photo_folds(bench.photos)
    ws_column = 3
    rows, found = [], {}
    for rate in bench.rates():
        for method in bench.methods():
            clean = bench.clean
            stego = {kind: bench.stego[kind, method, rate] for kind in FEATURE_SETS}
            found[rate, method, SRM] = learned(_ensemble(rng, subspace), clean["srm"], stego["srm"], folds)
            found[rate, method, SPAM_ML] = learned(_ensemble(rng, ml.SUBSPACE), clean["spam"], stego["spam"], folds)
            found[rate, method, WS] = fixed(clean["classic"][:, ws_column], stego["classic"][:, ws_column], folds)
            found[rate, method, BEST] = best_classic(clean["classic"], stego["classic"], folds)
            found[rate, method, FUSION] = learned(_fusion, clean["classic"], stego["classic"], folds, inner=False)
            for detector in DETECTORS:
                rows.append({"bits_per_colour_value": rate, "method": method, "detector": detector,
                             **measures(found[rate, method, detector], folds)})
    return rows, found


# ===================================================================== summaries

def run_summary(runs: list[list[dict]], picks: dict) -> list[dict]:
    """Mean, lowest and highest over the runs of each measure, per (rate, method, detector)."""
    summary = []
    for index, row in enumerate(runs[0]):
        same = [run[index] for run in runs]
        out = {"bits_per_colour_value": row["bits_per_colour_value"], "method": row["method"],
               "detector": row["detector"], "runs": len(runs)}
        for key in ("auc", "p_e", "caught_5pct", "false_alarms_5pct", "caught_5pct_test_threshold"):
            values = np.array([r[key] for r in same])
            out[key], out[key + "_low"], out[key + "_high"] = float(values.mean()), float(values.min()), float(values.max())
        out["auc_each_run"] = " ".join(f"{r['auc']:.3f}" for r in same)
        out["chance_p_e"] = ""
        if row["detector"] == BEST:
            chosen = picks[row["bits_per_colour_value"], row["method"]]
            out["picked_in_folds"] = ", ".join(f"{name} {chosen.count(name)}" for name in sorted(set(chosen),
                                               key=lambda n: (-chosen.count(n), n)))
        else:
            out["picked_in_folds"] = ""
        summary.append(out)
    return summary


def weighted_aucs(clean: np.ndarray, stego: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Pooled AUC under each row of bootstrap weights: the same numbers as
    ml_steganalysis._weighted_aucs, written as one matrix product so 20,000 draws take a moment."""
    wins = (stego[None, :] > clean[:, None]) + 0.5 * (stego[None, :] == clean[:, None])   # clean i, stego j
    return np.einsum("bi,bi->b", weights @ wins, weights) / weights.sum(axis=1) ** 2


def _pooled_gap(first: Scores, second: Scores, weights: np.ndarray) -> np.ndarray:
    """Photo-bootstrap draws of pooled AUC(first) - pooled AUC(second) on the same tiles."""
    return weighted_aucs(first.clean, first.stego, weights) - weighted_aucs(second.clean, second.stego, weights)


RIVALS = ((SPAM_ML, "spam", "SPAM"), (WS, "ws", "WS"), (BEST, "best_classic", "Best classic"),
          (FUSION, "fusion", "Fusion"))


def verdict(gaps: np.ndarray, low: float, high: float, rival: str) -> str:
    """'SRM-lite better' when every run's AUC difference AND the 95% bootstrap interval are above 0
    (the rival 'better' when all are below 0); 'borderline' when every run agrees but the interval's
    end is within BORDERLINE of 0; otherwise 'no clear difference'."""
    if gaps.min() > 0 and low > -BORDERLINE:
        return "SRM-lite better" if low > BORDERLINE else "borderline (SRM-lite ahead in every run)"
    if gaps.max() < 0 and high < BORDERLINE:
        return f"{rival} better" if high < -BORDERLINE else f"borderline ({rival} ahead in every run)"
    return "no clear difference"


def comparison(summary: list[dict], runs: list[list[dict]], main_scores: dict, photos: list[str],
               rng: np.random.Generator, draws: int = BOOTSTRAPS) -> list[dict]:
    """Per (rate, method): does SRM-lite beat SPAM, WS, the best classic detector and the fusion?
    Paired AUC differences (SRM-lite minus the rival) in each run and a photo bootstrap of the
    pooled AUC difference (main run), judged by verdict()."""
    weights = ml._photo_weights(photos, rng, draws)
    auc = {(r["bits_per_colour_value"], r["method"], r["detector"]): r["auc"] for r in summary}
    rows = []
    for rate, method in dict.fromkeys((r["bits_per_colour_value"], r["method"]) for r in summary):
        row = {"bits_per_colour_value": rate, "method": method,
               **{name: auc[rate, method, d] for name, d in (("srm_auc", SRM), ("spam_auc", SPAM_ML), ("ws_auc", WS),
                                                             ("best_classic_auc", BEST), ("fusion_auc", FUSION))}}
        for other, label, rival in RIVALS:
            gaps = np.array([next(r["auc"] for r in run if r["bits_per_colour_value"] == rate and r["method"] == method
                                  and r["detector"] == SRM)
                             - next(r["auc"] for r in run if r["bits_per_colour_value"] == rate and r["method"] == method
                                    and r["detector"] == other) for run in runs])
            boot = _pooled_gap(main_scores[rate, method, SRM], main_scores[rate, method, other], weights)
            low, high = float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))
            row[f"srm_minus_{label}"] = float(gaps.mean())
            row[f"srm_minus_{label}_low_run"], row[f"srm_minus_{label}_high_run"] = float(gaps.min()), float(gaps.max())
            row[f"srm_minus_{label}_bootstrap_low"], row[f"srm_minus_{label}_bootstrap_high"] = low, high
            row[f"srm_vs_{label}"] = verdict(gaps, low, high, rival)
        rows.append(row)
    return rows


def subspace_check(bench: Bench, rng: np.random.Generator, choices=SUBSPACE_CHECK) -> list[dict]:
    """SRM-lite AUC (mean over folds) with other numbers of features per learner, main run only.
    Shown to judge the fixed choice; never used to choose it."""
    folds = ml.photo_folds(bench.photos)
    rows = []
    for rate in bench.rates():
        for method in bench.methods():
            row = {"bits_per_colour_value": rate, "method": method}
            for d in choices:
                aucs = []
                for f in range(int(folds.max()) + 1):
                    train, test = folds != f, folds == f
                    score = _ensemble(rng, d)(bench.clean["srm"][train], bench.stego["srm", method, rate][train])
                    aucs.append(ml._auc(score(bench.clean["srm"][test]), score(bench.stego["srm", method, rate][test])))
                row[f"auc_{d}_per_learner"] = float(np.mean(aucs))
            rows.append(row)
    return rows


# ============================================================================= chart

def chart(summary: list[dict], rate: float = 0.20):
    import charts

    groups = (ml.TEAM_FLIPS, ml.TEAM_SAFE, ml.RANDOM_LSB, ml.LSB_MATCHING)
    colours = {SRM: charts.BLUE, SPAM_ML: charts.ORANGE, WS: "#1baf7a", BEST: "#eda100", FUSION: "#e87ba4"}
    labels = {SRM: "SRM-lite ensemble (4,290 features)", SPAM_ML: "SPAM ensemble (686 features)", WS: "WS",
              BEST: "Best classic, chosen on training photos", FUSION: "Fusion of the 7 classic scores"}
    figure, axes = charts.new_chart(
        "The rich model has the highest AUC against ±1 changes, but stays weak; against flips WS still wins",
        f"Detection AUC at {rate:g} hidden bits per colour value, 225 tiles of 128 x 128, 5-fold cross-validation by "
        f"photo; bar = mean of {summary[0]['runs']} runs, line = lowest to highest run; 0.5 = guessing",
        width=11.5, height=5.6)
    width = 0.16
    for k, detector in enumerate(DETECTORS):
        points = [next(r for r in summary if r["bits_per_colour_value"] == rate and r["method"] == m
                       and r["detector"] == detector) for m in groups]
        x = np.arange(len(groups)) + (k - 2) * (width + 0.01)
        mean = np.array([p["auc"] for p in points])
        axes.bar(x, mean - 0.5, width, bottom=0.5, color=colours[detector], label=labels[detector], linewidth=0)
        axes.vlines(x, [p["auc_low"] for p in points], [p["auc_high"] for p in points], color=charts.INK_SECONDARY,
                    linewidth=1)
        if detector == SRM:
            for xi, value, point in zip(x, mean, points):
                axes.text(xi, max(value, point["auc_high"]) + 0.008, f"{value:.2f}", ha="center", va="bottom",
                          fontsize=8, color=charts.INK)
    axes.axhline(0.5, color=charts.INK_MUTED, linewidth=0.8)
    axes.set_xticks(np.arange(len(groups)), groups, fontsize=9.5)
    axes.set_ylim(0.4, 1.02)
    charts.axis_labels(axes, "", "Detection AUC")
    handles, names = axes.get_legend_handles_labels()
    box = figure.legend(handles, names, loc="lower center", ncol=3, frameon=False, fontsize=9, handlelength=1.4)
    for text in box.get_texts():
        text.set_color(charts.INK_SECONDARY)
    figure.subplots_adjust(left=0.07, right=0.98, bottom=0.2, top=0.8)
    return charts.save(figure, common.RESULTS / "srm_benchmark.png")


# ============================================================================== main

def _table(name: str, title: str, rows: list[dict], columns: list[str] | None = None) -> None:
    common.write_table(name, ml._rounded(rows))
    common.print_table(title, ml._rounded(rows), columns)


def main(seeds=RUN_SEEDS) -> dict[str, list[dict]]:
    """Run the benchmark; returns the tables at full precision (the CSV files are rounded to 3 decimals)."""
    import time

    start = time.time()
    tiles = ml.experiment_tiles()
    out = {"srm_submodels": submodel_table()}
    _table("srm_submodels", f"SRM-lite: {FEATURES} features (T = {T}, 4 neighbouring residuals, sign and direction "
           "symmetry)", out["srm_submodels"])
    print(f"\nRich-model benchmark: {len(tiles)} tiles of {ml.TILE} x {ml.TILE}, {len(ml.METHODS)} methods, "
          f"{', '.join(f'{r:g}' for r in ml.RATES)} bits per colour value, runs with seeds {', '.join(map(str, seeds))}.")
    clean = clean_features(tiles)
    runs, picks, main_scores, main_bench = [], {}, None, None
    for seed in seeds:
        rng = np.random.default_rng(seed)
        bench = build_bench(tiles, rng, clean=clean)
        rows, found = evaluate(bench, rng)
        runs.append(rows)
        for (rate, method, detector), scores in found.items():
            if detector == BEST:
                picks.setdefault((rate, method), []).extend(scores.picked)
        if main_scores is None:
            main_scores, main_bench = found, bench
        print(f"  run with seed {seed} done ({time.time() - start:.0f} s)")

    summary = run_summary(runs, picks)
    folds = ml.photo_folds(main_bench.photos)
    chance_rng = np.random.default_rng(ml.SEED + 1)
    for row in summary:
        scores = main_scores[row["bits_per_colour_value"], row["method"], row["detector"]]
        row["chance_p_e"] = chance_p_e(scores, folds, chance_rng)
        row["threshold_by_fold_main_run"] = " ".join(f"{t:.3f}" for t in scores.thresholds)
    out["srm_benchmark"] = summary
    _table("srm_benchmark", "Every detector on photos it never saw (mean of the runs; caught and false alarms at the "
           "5% threshold set on the training photos; caught at a threshold set on the test photos = upper bound)",
           summary, ["bits_per_colour_value", "method", "detector", "auc", "auc_low", "auc_high", "p_e", "chance_p_e",
                     "caught_5pct", "false_alarms_5pct", "caught_5pct_test_threshold"])
    out["srm_comparison"] = comparison(summary, runs, main_scores, main_bench.photos, np.random.default_rng(ml.SEED + 2))
    _table("srm_comparison", "Does the rich model beat SPAM, WS, the best classic detector and the fusion? (AUC "
           "differences: mean and range of the runs, photo bootstrap of the main run)", out["srm_comparison"],
           ["bits_per_colour_value", "method", "srm_auc", "spam_auc", "ws_auc", "srm_minus_spam",
            "srm_minus_spam_bootstrap_low", "srm_minus_spam_bootstrap_high", "srm_vs_spam", "srm_minus_ws", "srm_vs_ws",
            "srm_vs_best_classic", "srm_vs_fusion"])
    out["srm_subspace"] = subspace_check(main_bench, np.random.default_rng(ml.SEED + 3))
    _table("srm_subspace", "Check (main run, not used to choose): SRM-lite AUC with other numbers of features per "
           "learner", out["srm_subspace"])
    print("\nChart:", chart(summary).name)
    print(f'Tables and the chart are in the "results" folder ({time.time() - start:.0f} s).')
    return out


if __name__ == "__main__":
    main()
