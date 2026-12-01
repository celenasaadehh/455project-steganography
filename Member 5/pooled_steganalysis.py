"""Quantitative and pooled steganalysis: what an attacker learns beyond "yes or no".

The detection experiment (steganalysis.py) asks one question about one picture: is something
hidden in it? A real attacker can learn more. This script measures two things.

PART 1. HOW BIG IS THE MESSAGE? (quantitative steganalysis)
RS analysis (Fridrich, Goljan and Du, ACM Multimedia and Security Workshop 2001), sample pair
analysis, SPA (Dumitrescu, Wu and Wang, IEEE Transactions on Signal Processing 2003) and weighted
stego analysis, WS (Fridrich and Goljan, SPIE 2004, with the predictor of Ker and Boehme, SPIE
2008) do not only say "yes" or "no": each one estimates the share p of colour values that carry
a hidden bit. The attacker turns that into a size: p x (number of colour values) / 8 bytes
(one value per pixel in a black-and-white picture). Ker (SPIE 2004) showed that such estimates
have a bias (what a clean picture reads) and a spread that both depend on the picture, so both
are measured here.
The estimators are built for plain LSB, where a hidden bit changes its value half the time: they
really count CHANGES and multiply by 2. The team's method uses matrix embedding (Crandall 1998;
Westfeld, "F5", Information Hiding 2001): in each group of 7 values the 3 hidden bits already
match by chance 1 time in 8, otherwise exactly one value changes. So 3 bits cost 7/8 of a change,
0.29 changes per bit instead of 0.5, and the estimators should read only 0.29 / 0.5 = 7/12 = 58%
of the true size. With safe ±1 changes (hardening.py), half of the changes move a value AWAY from
its flipped partner, which the estimators count as negative, so they should read about zero.
Compared on the 51 photo tiles of 256 x 256 of the detection experiment, at 0.02 to 0.2 message
bits per colour value:
  Random LSB                last bits overwritten at random positions (what the estimators expect)
  Team's method (flips)     Member 1's embed() with flips (hardening.flips())
  Team's method (safe ±1)   Member 1's embed() with safe ±1 changes (hardening.plus_minus_one())
Every method hides the same number of bits in a picture: the message plus the 47 bytes that the
team's method always writes with it (the 43-byte public header and the 4-byte check value). That
total is the "true size" below. The bias correction subtracts the typical clean reading measured
on the OTHER photos only (leave one photo out), never on the photo being measured.

PART 2. MANY PICTURES FROM ONE SENDER (pooled steganalysis)
A sender who spreads small messages over K pictures can hope that each picture on its own passes.
But the attacker can average a detector over all K pictures from that sender (Ker, "Batch
steganography and pooled steganalysis", Information Hiding 2006). The detector's noise shrinks
like 1 / sqrt(K) while the signal stays, so if the pictures were independent, the evidence would
grow like sqrt(K). This is the batch form of the square root law (Ker, "A capacity result for batch
steganography", IEEE Signal Processing Letters 2007; Ker, Pevny, Kodovsky and Fridrich, "The square
root law of steganographic capacity", ACM Multimedia and Security Workshop 2008): the message a
sender can hide safely grows only with the square root of the cover size.
Pictures: 128 x 128 tiles from the same 15 photos, at most 16 per photo, SPREAD EVENLY over each
photo (pool_tiles). steganalysis.photo_tiles keeps tiles in reading order, so the first 16 tiles of
a big photo are its top rows only; for the retina photo (121 tiles) those are its black border.
Messages of 0.02, 0.05 and 0.1 message bits per colour value; the three methods above and a fourth:
  Team's method (safe ±1, no forced flips)   a fix for a leak this experiment found. At 0 and 255
      a ±1 change can only go one way (0 -> 1, 255 -> 254), and that way IS the flip. Here, when the
      one value that matrix embedding would change is 0 or 255, it stays as it is and two other
      values of its group of 7 change by ±1 instead, chosen so that the 3 hidden bits come out the
      same (no_forced_flips below). Member 1's reader is unchanged.
Why the leak shows: WS gives no weight to values of 0 and 255. In a channel that is almost entirely
0, such as the green channel of the retina photo's black border (99.8% zeros in one tile), WS weighs
only the few values above 0. Every 0 -> 1 change adds a weighed value that leans exactly towards its
flipped partner, so the channel reads close to 2 (a full share, doubled) and the tile close to
2/3, almost whatever the message size.
Pooled score = mean WS reading over the K pictures, as in Ker (2006), and the same for SPA. A smarter
attacker can also take the MEDIAN: a few very textured tiles (grass, gravel) read anywhere from -0.48
to 0.90 when clean and drag a mean around, but not a median. For each of 1,000 random splits, the 15 photos are
divided into two halves: clean pools are drawn from one half only, stego pools from the other half
only, and no tile appears twice in one pool. Tiles of one photo share lighting, texture and earlier
JPEG compression, so their readings are alike; with a photo on both sides, the attacker would partly
compare a photo with itself (and a tile with its own stego version), which flatters the attacker.
Every half has at least 77 tiles, so the rule holds up to K = 50. Result: AUC (0.5 = guessing,
1.0 = always caught) for K = 1, 2, 5, 10, 20, 50, and the AUC the square root law predicts if the K
pictures were independent, AUC_K = Phi(sqrt(K) x Phi^-1(AUC_1)) (two normal distributions whose
spread shrinks with sqrt(K)).
How sure is each AUC? Averaging over 1,000 splits removes the luck of the draw, but not the luck of
having these 15 photos. Three numbers say how much to trust it:
  Split range        5% to 95% of the AUC within one split: what one attacker sees whose clean
                     pictures come from 7 or 8 photos, against a sender with the other photos.
  Photo error        the leave-one-photo-out jackknife (Quenouille 1949; Tukey 1958; Efron and
                     Tibshirani, "An Introduction to the Bootstrap", 1993): the whole analysis again
                     with each photo left out in turn, on the same splits and the same random pools,
                     so that only the photo changes. Its standard error says how much the AUC depends
                     on which photos were used.
  Sign-flip test     Fisher's randomisation test ("The Design of Experiments", 1935): each tile's
                     shift (stego reading minus clean reading) gets a random sign, 100 times. That is
                     what this design gives when the hidden data has no direction, with exactly the
                     same tiles and the same sizes of shift. The p-value is the share of those AUCs
                     that reach the real one.
A paired sign test per tile and per photo asks the simpler question: does a reading go up at all?
The same is repeated for a careful sender who uses only tiles with under 1% of values at 0 or 255,
and without the retina photo.
Spreading (Ker 2006): the TOTAL hidden data, header included, is fixed, and the sender chooses over
how many pictures to spread it. Every picture repeats the 47 bytes, so the rates here count
everything hidden: a 128 x 128 black-and-white tile needs 0.023 bits per value for the header alone,
so the thinnest spread is 0.025. Two settings: the attacker sees only the pictures that carry data
(one picture's worth at 0.1 in 1, 2 or 4 pictures; ten pictures' worth in 10, 20 or 40), or, as in
Ker's batch setting, the sender always sends 20 pictures and hides five pictures' worth at 0.1 in 5,
10 or all 20 of them.

embed() draws a fresh random salt for every picture; here the salts come from the seeded random
generator (fixed_salts), so every run makes exactly the same pictures and gives the same numbers.
JPEG output is not tested: its DCT-QIM changes are not what these last-bit estimators model.

Run from the "Member 5" folder:
    python pooled_steganalysis.py
Tables and charts are saved in the "results" folder.
"""
from __future__ import annotations

import statistics
from contextlib import contextmanager
from unittest import mock

import numpy as np
from scipy.stats import binomtest

import common
import hardening
import steganalysis
from common import image_stego
from detect import rs_estimate, spa_estimate, ws_estimate

SEED = 1701
SIZE_RATES = (0.02, 0.05, 0.10, 0.20)        # message bits per colour value; the team's method holds up to ~0.21
POOL_RATES = (0.02, 0.05, 0.10)              # small messages (bits per colour value; the 47 bytes come on top)
POOL_TILE = 128
POOL_TILES_PER_PHOTO = 16                    # spread evenly over each photo: 205 tiles
POOL_SIZES = (1, 2, 5, 10, 20, 50)
SPLITS = 1000                                # random halvings of the 15 photos into a clean side and a stego side
POOLS_PER_SIDE = 50                          # clean pools and stego pools drawn in each split
NULL_SPLITS = 200                            # splits for the sign-flip test (each random sign costs a pooled AUC)
NULL_DRAWS = 100                             # random sign patterns in the sign-flip test
SPREAD_RATES = (0.10, 0.05, 0.025)           # spreading: HIDDEN bits per colour value per picture, header included
SPREAD_TOTALS = (1, 10)                      # total hidden data, in pictures' worth at 0.1 hidden bits per value
BATCH = 20                                   # Ker's batch: the sender always sends 20 pictures,
BATCH_TOTAL = 5                              # with 5 pictures' worth at 0.1 hidden in 5, 10 or 20 of them
TARGETS = (0.75, 0.9)                        # AUC levels for "how many pictures before the sender is caught?"
SATURATED = 0.01                             # at least 1% of the values at 0 or 255: pure black or white areas
LEAK = 0.05                                  # a WS shift (stego minus clean) above this on one tile is a leak
DARK_PHOTO = "retina"                        # the photo whose black border leaks; pooled results are also given without it
OVERHEAD = image_stego.HEADER_BYTES + 4      # public header + CRC-32 check value, written with every message
MATRIX_SHARE = 7 / 12                        # estimate / true size expected for 3 bits in 7 values with flips

LSB = "Random LSB"
FLIPS = hardening.FLIPS                      # "Team's method (flips)"
SAFE = "Team's method (safe ±1)"
NO_FORCED = "Team's method (safe ±1, no forced flips)"
METHODS = (LSB, FLIPS, SAFE)                 # part 1
POOL_METHODS = (LSB, FLIPS, SAFE, NO_FORCED)  # part 2
THEORY = {LSB: 1.0, FLIPS: MATRIX_SHARE, SAFE: 0.0}
ESTIMATORS = {"RS analysis": rs_estimate, "SPA": spa_estimate, "WS": ws_estimate}
POOL_READINGS = {"WS": ws_estimate, "SPA": spa_estimate}
POOLINGS = {"mean": np.mean, "median": np.median}      # how the K readings of one sender become one score
POOL_DETECTORS = tuple(f"{reading} {pooling}" for reading in POOL_READINGS for pooling in POOLINGS)
ALL_TILES = "all tiles"
UNSATURATED = "no pure black or white areas"
WITHOUT_DARK = f"without the {DARK_PHOTO} photo"
ONLY_DATA = "attacker sees only the pictures with data"
FIXED_BATCH = f"sender always sends {BATCH} pictures"


# ================================================================== hiding

def values(pixels: np.ndarray) -> np.ndarray:
    """The colour values a message can use (one per pixel in a black-and-white tile)."""
    return steganalysis._values(pixels)


def saturation(pixels: np.ndarray) -> float:
    """Share of the colour values that are 0 or 255 (pure black or white, or a fully saturated colour)."""
    return float(np.isin(values(pixels), (0, 255)).mean())


def ws_readable_share(pixels: np.ndarray) -> float:
    """Share of values that WS can weigh (not 0 or 255) in the emptiest colour channel. Near 0 means a
    channel that is almost entirely black or white, where a few changes decide WS's whole reading."""
    v = values(pixels)
    v = v[:, :, None] if v.ndim == 2 else v
    return min(float(((v[:, :, c] > 0) & (v[:, :, c] < 255)).mean()) for c in range(v.shape[2]))


def hidden_bytes(pixels: np.ndarray, rate: float) -> int:
    """Everything hidden in the picture: the message plus the header and check value."""
    return hardening.message_bytes(pixels, rate) + OVERHEAD


def hidden_rate(value_count: int, rate: float) -> float:
    """What a message of `rate` bits per colour value really hides, header included, in bits per value."""
    return 8 * (int(rate * value_count / 8) + OVERHEAD) / value_count


@contextmanager
def fixed_salts(rng: np.random.Generator):
    """Inside this block, embed()'s random salt comes from rng, so a run can be repeated exactly.
    The salt only chooses the route through the picture, so the pictures are statistically the same."""
    with mock.patch("os.urandom", side_effect=lambda n: rng.bytes(n)):
        yield


# For each change t (1 to 7) of the 3 hidden bits of a group: the pairs of positions a, b with a XOR b = t.
# Changing both values of a pair changes the hidden bits exactly as changing position t would.
PAIRS = {t: [(a, b) for a in range(1, 8) for b in range(a + 1, 8) if a ^ b == t] for t in range(1, 8)}


@contextmanager
def no_forced_flips(rng: np.random.Generator, log: list | None = None):
    """Safe ±1 (hardening.plus_minus_one) with one more rule; Member 1's reader is unchanged.

    When the one value of a group that matrix embedding changes is 0 or 255, where ±1 can only be the
    flip, it is put back and the two values of a pair from PAIRS change by ±1 instead (each change has
    3 pairs, which cover the other 6 positions; one with neither value at 0 or 255 is picked at random).
    If every pair holds a 0 or a 255 (which needs 4 or more of the 7 values at 0 or 255), the flip
    stays. log, if given, collects for each write how many changes were forced to be flips and how many
    of them were moved to a pair."""
    with hardening.plus_minus_one(rng, safe=True):
        inner = image_stego._Spatial.write

        def write(self, data, seed, header=False):
            before = self.rgb.copy()
            inner(self, data, seed, header)                  # Member 1's choice of values, then ±1
            groups = self._indices(len(data), seed, header)  # the groups of 7 values this write used
            old = before[groups].astype(np.int16)
            forced = moved = 0
            for row, column in zip(*np.nonzero(old != self.rgb[groups])):
                if old[row, column] not in (0, 255):
                    continue
                forced += 1
                pairs = [(a, b) for a, b in PAIRS[column + 1]
                         if old[row, a - 1] not in (0, 255) and old[row, b - 1] not in (0, 255)]
                if not pairs:
                    continue
                moved += 1
                self.rgb[groups[row, column]] = old[row, column]
                for position in pairs[int(rng.integers(len(pairs)))]:
                    self.rgb[groups[row, position - 1]] = old[row, position - 1] + int(rng.choice((-1, 1)))
            if log is not None:
                log.append({"forced_to_flip": forced, "moved_to_a_pair": moved})

        image_stego._Spatial.write = write
        try:
            yield
        finally:
            image_stego._Spatial.write = inner


def random_lsb(pixels: np.ndarray, bits: int, rng: np.random.Generator) -> np.ndarray:
    """Plain LSB: `bits` last bits overwritten at random positions (one value per pixel in a grey tile)."""
    if bits > values(pixels).size:
        raise ValueError(f"{bits} bits do not fit in {values(pixels).size} colour values")
    out = steganalysis.random_lsb(values(pixels), bits, rng)
    return np.stack([out] * 3, axis=-1) if out.ndim == 2 else out


def make_stego(method: str, pixels: np.ndarray, rate: float, rng: np.random.Generator,
               refused: list | None = None, hidden: bool = False) -> np.ndarray:
    """The tile with a random message hidden by `method`. rate = message bits per colour value; with
    hidden=True it counts everything hidden, header included (the spreading test). If embed()'s own
    extraction check refuses a ±1 picture (PayloadError), it is made again with a new salt and counted
    in `refused`. A message that does not fit raises CapacityError for every method."""
    total = int(rate * values(pixels).size / 8) if hidden else hidden_bytes(pixels, rate)
    if total < OVERHEAD:
        raise image_stego.CapacityError(f"{total} bytes cannot even hold the {OVERHEAD} bytes of header")
    if method == LSB:
        return random_lsb(pixels, total * 8, rng)
    message = rng.integers(0, 256, total - OVERHEAD, dtype=np.uint8).tobytes()
    with fixed_salts(rng):
        if method == FLIPS:
            with hardening.flips():
                return hardening.embed_pixels(pixels, message)
        for _ in range(5):
            try:
                with hardening.plus_minus_one(rng, safe=True) if method == SAFE else no_forced_flips(rng):
                    return hardening.embed_pixels(pixels, message)
            except image_stego.PayloadError:
                if refused is not None:
                    refused.append(method)
    raise image_stego.PayloadError(f"{method} was refused by embed()'s check five times for one tile")


def pool_tiles(size: int = POOL_TILE, limit: int = POOL_TILES_PER_PHOTO) -> dict[str, np.ndarray]:
    """Tiles of size x size, at most `limit` per photo, spread evenly over each photo: all tiles in
    reading order, then `limit` of them at equal steps from the first to the last. (The first `limit`
    in reading order would keep only the top of a big photo: the retina photo's black border.)"""
    every = steganalysis.photo_tiles(size, None)
    by_photo: dict[str, list[str]] = {}
    for name in every:
        by_photo.setdefault(steganalysis.photo_of(name), []).append(name)
    chosen = {}
    for names in by_photo.values():
        picks = names if len(names) <= limit else [names[i] for i in
                                                   np.round(np.linspace(0, len(names) - 1, limit)).astype(int)]
        chosen.update({name: every[name] for name in picks})
    return chosen


# ======================================================= part 1: message size

def readings(pixels: np.ndarray) -> dict[str, float]:
    """Each estimator's estimated share of colour values carrying a hidden bit."""
    return {name: estimate(pixels) for name, estimate in ESTIMATORS.items()}


def size_readings(tiles: dict[str, np.ndarray], clean: dict[str, dict], rng: np.random.Generator,
                  refused: list | None = None) -> list[dict]:
    """One row per tile, method and message size: true size, values changed and every estimator's reading."""
    rows = []
    for rate in SIZE_RATES:
        for name, pixels in tiles.items():
            for method in METHODS:
                stego = make_stego(method, pixels, rate, rng, refused)
                row = {"tile": name, "photo": steganalysis.photo_of(name), "black_and_white": steganalysis.is_grey(pixels),
                       "share_at_0_or_255": round(saturation(pixels), 4),
                       "method": method, "bits_per_colour_value": rate, "colour_values": values(pixels).size,
                       "message_bytes": hardening.message_bytes(pixels, rate), "true_hidden_bytes": hidden_bytes(pixels, rate),
                       "values_changed": int(np.count_nonzero(values(stego) != values(pixels)))}
                for estimator, share in readings(stego).items():
                    row[f"{estimator} clean"] = round(clean[name][estimator], 6)
                    row[f"{estimator} stego"] = round(share, 6)
                rows.append(row)
    return rows


def bias_without_photo(clean: dict[str, dict]) -> dict[tuple[str, str], float]:
    """For each photo and estimator, the median clean reading of the tiles of all OTHER photos:
    the typical bias an attacker could learn without ever seeing that photo."""
    photos = sorted({steganalysis.photo_of(name) for name in clean})
    return {(photo, estimator): statistics.median(r[estimator] for name, r in clean.items()
                                                    if steganalysis.photo_of(name) != photo)
            for photo in photos for estimator in ESTIMATORS}


def estimated_bytes(row: dict, estimator: str, bias: float = 0.0) -> float:
    """The attacker's size estimate: (reading - bias) x number of colour values / 8."""
    return (row[f"{estimator} stego"] - bias) * row["colour_values"] / 8


def _quartiles(numbers) -> tuple[float, float, float]:
    """Median, 25th and 75th percentile (the middle half of the tiles lies in between)."""
    q25, q50, q75 = np.quantile(np.asarray(list(numbers), dtype=float), [0.25, 0.5, 0.75])
    return round(float(q50), 3), round(float(q25), 3), round(float(q75), 3)


def size_summary(rows: list[dict], clean: dict[str, dict]) -> list[dict]:
    """Median and spread of estimated size / true size, as read and after removing the typical bias."""
    bias = bias_without_photo(clean)
    summary = []
    for method in METHODS:
        for rate in SIZE_RATES:
            group = [r for r in rows if r["method"] == method and r["bits_per_colour_value"] == rate]
            for estimator in ESTIMATORS:
                median, low, high = _quartiles(estimated_bytes(r, estimator) / r["true_hidden_bytes"] for r in group)
                c_median, c_low, c_high = _quartiles(estimated_bytes(r, estimator, bias[(r["photo"], estimator)])
                                                     / r["true_hidden_bytes"] for r in group)
                summary.append({
                    "method": method, "bits_per_colour_value": rate, "estimator": estimator,
                    "true_hidden_bytes_median": int(statistics.median(r["true_hidden_bytes"] for r in group)),
                    "estimated_bytes_median": int(round(statistics.median(estimated_bytes(r, estimator) for r in group))),
                    "ratio_median": median, "ratio_q25": low, "ratio_q75": high,
                    "ratio_after_bias_median": c_median, "ratio_after_bias_q25": c_low, "ratio_after_bias_q75": c_high,
                    "ratio_in_theory": round(THEORY[method], 3),
                    "changes_per_hidden_bit": round(sum(r["values_changed"] for r in group)
                                                    / sum(8 * r["true_hidden_bytes"] for r in group), 4),
                })
    return summary


def bias_table(tiles: dict[str, np.ndarray], clean: dict[str, dict]) -> list[dict]:
    """What each estimator reads on the clean tiles (it should be 0)."""
    rows = []
    for estimator in ESTIMATORS:
        shares = {name: clean[name][estimator] for name in tiles}
        median, low, high = _quartiles(shares.values())
        worst = max(shares, key=shares.get)
        rows.append({"estimator": estimator, "median_clean_reading": median, "q25": low, "q75": high,
                     "lowest": round(min(shares.values()), 3), "highest": round(shares[worst], 3), "highest_tile": worst,
                     "median_clean_reading_in_bytes": int(round(statistics.median(
                         shares[n] * values(tiles[n]).size / 8 for n in tiles)))})
    return rows


def saturation_table(rows: list[dict]) -> list[dict]:
    """Median estimated / true size for the team's method, on tiles with and without pure black or white areas."""
    table = []
    for method in (FLIPS, SAFE):
        for label, keep in ((f"at least {SATURATED:.0%} of values at 0 or 255", lambda s: s >= SATURATED),
                            ("the other tiles", lambda s: s < SATURATED)):
            group = [r for r in rows if r["method"] == method and keep(r["share_at_0_or_255"])]
            for estimator in ESTIMATORS:
                row = {"method": method, "tiles": label, "tile_count": len({r["tile"] for r in group}),
                       "estimator": estimator}
                for rate in SIZE_RATES:
                    row[f"ratio_median_at_{rate:g}"] = round(statistics.median(
                        estimated_bytes(r, estimator) / r["true_hidden_bytes"] for r in group
                        if r["bits_per_colour_value"] == rate), 3)
                table.append(row)
    return table


# ================================================== part 2: pooled steganalysis

def pool_scores(tiles: dict[str, np.ndarray], rng: np.random.Generator, refused: list | None = None,
                rates=POOL_RATES, hidden: bool = False):
    """Detector readings of every tile, clean and with each method and message size, and for each
    stego tile how many values changed and how many of those were 0 or 255 in the COVER."""
    names = list(tiles)
    clean = {d: np.array([f(tiles[n]) for n in names]) for d, f in POOL_READINGS.items()}
    stego, changes = {}, {}
    for rate in rates:
        for method in POOL_METHODS:
            pictures = [make_stego(method, tiles[n], rate, rng, refused, hidden) for n in names]
            for reading, f in POOL_READINGS.items():
                stego[(method, rate, reading)] = np.array([f(p) for p in pictures])
            changed = [values(p) != values(tiles[n]) for n, p in zip(names, pictures)]
            changes[(method, rate)] = (np.array([c.sum() for c in changed]),
                                       np.array([(c & np.isin(values(tiles[n]), (0, 255))).sum()
                                                 for n, c in zip(names, changed)]))
    return names, clean, stego, changes


def photo_splits(tile_photos: list[str], count: int, rng: np.random.Generator) -> list[tuple[np.ndarray, np.ndarray]]:
    """`count` random halvings of the photos: (tiles of the clean side, tiles of the stego side).
    All tiles of one photo are always on the same side. With an odd number of photos, the extra
    photo goes to either side at random."""
    photos = sorted(set(tile_photos))
    if len(photos) < 2:
        raise ValueError("splitting by photo needs tiles from at least 2 photos")
    where = np.asarray(tile_photos)
    splits = []
    for _ in range(count):
        order = rng.permutation(len(photos))
        cut = len(photos) // 2 + (int(rng.integers(0, 2)) if len(photos) % 2 else 0)
        clean_side = np.isin(where, [photos[i] for i in order[:cut]])
        splits.append((np.flatnonzero(clean_side), np.flatnonzero(~clean_side)))
    return splits


def side_masks(splits, tile_count: int) -> np.ndarray:
    """(2, splits, tiles) True where a tile is on the clean side (0) or the stego side (1) of a split."""
    sides = np.zeros((2, len(splits), tile_count), bool)
    for i, (clean, stego) in enumerate(splits):
        sides[0, i, clean] = sides[1, i, stego] = True
    return sides


def pool_keys(split_count: int, tile_count: int, rng: np.random.Generator, pools: int = POOLS_PER_SIDE) -> np.ndarray:
    """A random key for every side, split, pool and tile: a pool takes the k allowed tiles with the
    smallest keys. Keeping the keys and only changing which tiles are allowed (leave one photo out)
    keeps every pool that did not use that photo exactly as it was."""
    return rng.random((2, split_count, pools, tile_count), dtype=np.float32)


def draws_from_keys(keys: np.ndarray, sides: np.ndarray, k: int, allowed=None) -> tuple[np.ndarray, np.ndarray]:
    """Clean and stego pools of k different tiles, each shaped (splits, pools, k), in random order:
    the k tiles of the right side (and of `allowed`, if given) with the smallest keys."""
    mask = sides if allowed is None else sides & np.asarray(allowed, bool)
    if (mask.sum(axis=2) < k).any():
        raise ValueError(f"a side has fewer than {k} tiles, so a pool of {k} different tiles cannot be drawn")
    draws = []
    for side in range(2):
        masked = np.where(mask[side][:, None, :], keys[side], np.inf)
        part = np.argpartition(masked, k - 1, axis=2)[:, :, :k]
        order = np.argsort(np.take_along_axis(masked, part, axis=2), axis=2)
        draws.append(np.take_along_axis(part, order, axis=2))
    return draws[0], draws[1]


def draw_pools(side: np.ndarray, k: int, count: int, rng: np.random.Generator) -> np.ndarray:
    """`count` pools of k different tiles each from one side (each row: tile numbers, no repeats)."""
    if k > side.size:
        raise ValueError(f"cannot draw {k} different tiles from {side.size}")
    keys = rng.random((count, side.size))
    return side[np.argsort(keys, axis=1)[:, :k]]


def pool_draws(splits, k: int, rng: np.random.Generator, pools: int = POOLS_PER_SIDE) -> tuple[np.ndarray, np.ndarray]:
    """For every split, `pools` clean pools and `pools` stego pools of k pictures: two arrays of tile
    numbers shaped (splits, pools, k). The same draws are used for every method, message size and
    detector, so they are all compared on exactly the same pictures."""
    tile_count = splits[0][0].size + splits[0][1].size
    return draws_from_keys(pool_keys(len(splits), tile_count, rng, pools), side_masks(splits, tile_count), k)


def pooled_scores(scores: np.ndarray, pools: np.ndarray, pool=np.mean, used: int | None = None,
                  clean_scores: np.ndarray | None = None) -> np.ndarray:
    """The pooled score of every pool. With `used`, only the first `used` pictures of a pool carry data;
    the others are sent clean and give their clean reading (Ker's fixed batch)."""
    readings = scores[pools]
    if used is not None and used < pools.shape[-1]:
        readings[..., used:] = clean_scores[pools[..., used:]]
    return pool(readings, axis=-1)


def split_aucs(clean_pooled: np.ndarray, stego_pooled: np.ndarray) -> np.ndarray:
    """AUC within each split (clean pools against stego pools, both shaped (splits, pools)); ties count half."""
    clean, stego = clean_pooled[:, None, :], stego_pooled[:, :, None]
    return (stego > clean).mean(axis=(1, 2)) + 0.5 * (stego == clean).mean(axis=(1, 2))


def pooled_auc(clean_scores: np.ndarray, stego_scores: np.ndarray, draws, pool=np.mean,
               used: int | None = None) -> dict[str, float]:
    """Pooled score = pool (mean or median) of the readings in a pool. AUC within each split (clean pools
    from one half of the photos against stego pools from the other half), averaged over the splits, and
    the 5% and 95% points of the AUC of single splits.
    No "caught at 5% false alarms" here: the clean pools of one split all come from the same 7 or 8
    photos, so a threshold set on them would wrongly flag far more than 5% of other innocent senders."""
    clean_pools, stego_pools = draws
    aucs = split_aucs(pooled_scores(clean_scores, clean_pools, pool),
                      pooled_scores(stego_scores, stego_pools, pool, used, clean_scores))
    q05, q95 = np.quantile(aucs, [0.05, 0.95])
    return {"auc": float(aucs.mean()), "split_auc_q05": float(q05), "split_auc_q95": float(q95)}


def jackknife(left_out: dict[str, float]) -> dict:
    """Photo-level uncertainty from the AUCs with each photo left out in turn: the jackknife standard
    error sqrt((n - 1) / n x sum of (AUC_i - their mean)^2), and the lowest and highest of those AUCs."""
    photos = list(left_out)
    aucs = np.array([left_out[p] for p in photos], dtype=float)
    error = np.sqrt((aucs.size - 1) / aucs.size * ((aucs - aucs.mean()) ** 2).sum())
    return {"photo_se": round(float(error), 3),
            "auc_lowest_without_one_photo": round(float(aucs.min()), 3), "photo_left_out_for_lowest": photos[aucs.argmin()],
            "auc_highest_without_one_photo": round(float(aucs.max()), 3), "photo_left_out_for_highest": photos[aucs.argmax()]}


def independent_auc(auc_one: float, k: int) -> float:
    """Square root law prediction: the AUC of K independent pictures, from the AUC of one picture
    (two normal distributions with equal spread; averaging K pictures divides the spread by sqrt(K))."""
    normal = statistics.NormalDist()
    auc_one = min(max(auc_one, 1e-9), 1 - 1e-9)
    return normal.cdf(np.sqrt(k) * normal.inv_cdf(auc_one))


def pictures_needed(aucs: dict[int, float], target: float) -> str:
    """The pool sizes between which the AUC first reaches the target ("11 to 20": not at 10, but at 20)."""
    sizes = sorted(aucs)
    for i, k in enumerate(sizes):
        if aucs[k] >= target:
            return str(k) if i == 0 or sizes[i - 1] + 1 == k else f"{sizes[i - 1] + 1} to {k}"
    return f"more than {sizes[-1]}"


def _needed_upper(needed: str) -> float:
    """The largest number of pictures a pictures_needed() answer allows (for sorting)."""
    return float("inf") if needed.startswith("more") else float(needed.split()[-1])


def pictures_needed_if_independent(auc_one: float, target: float, cap: int = 1000) -> str:
    """K at which the square root law prediction reaches the target: (z(target) / z(AUC_1))^2."""
    normal = statistics.NormalDist()
    if auc_one <= 0.5:
        return "never"
    if auc_one >= target:
        return "1"
    k = int(np.ceil((normal.inv_cdf(target) / normal.inv_cdf(auc_one)) ** 2))
    return str(k) if k <= cap else f"more than {cap}"


def _photo_configs(tile_photos, groups: dict | None, leave_one_out: bool) -> tuple[dict, dict]:
    """The tile sets to measure: all tiles and each extra group (label -> mask), and each photo left out."""
    where = np.asarray(tile_photos)
    configs = {ALL_TILES: np.ones(where.size, bool), **{label: np.asarray(m, bool) for label, m in (groups or {}).items()}}
    left_out = {p: where != p for p in sorted(set(tile_photos))} if leave_one_out else {}
    return configs, left_out


def pooled_detection(tile_photos: list[str], clean: dict, stego: dict, rng: np.random.Generator,
                     groups: dict | None = None, leave_one_out: bool = True, split_count: int = SPLITS,
                     pools: int = POOLS_PER_SIDE) -> tuple[list[dict], dict, int]:
    """AUC of the pooled detectors for every pool size that every split can fill: on all tiles, on each
    extra group of tiles (label -> mask, e.g. a careful sender) and with each photo left out in turn.
    All use the same splits and random keys, so leaving a photo out only changes the pools that held it.
    Returns the rows (all tiles with the photo-level uncertainty, the groups, and WITHOUT_DARK), the
    leave-one-photo-out AUCs {photo: {(method, rate, detector, k): auc}} and the smallest side."""
    configs, left_out = _photo_configs(tile_photos, groups, leave_one_out)
    splits = photo_splits(tile_photos, split_count, rng)
    sides = side_masks(splits, len(tile_photos))
    every = {**configs, **{("without", p): m for p, m in left_out.items()}}
    room = {c: int((sides & m).sum(axis=2).min()) for c, m in every.items()}
    results: dict = {c: {} for c in every}
    for k in POOL_SIZES:
        keys = pool_keys(split_count, len(tile_photos), rng, pools)
        for config, mask in every.items():
            if k > room[config]:
                continue
            draws = draws_from_keys(keys, sides, k, mask)
            for (method, rate, reading), scores in stego.items():
                for pooling, pool in POOLINGS.items():
                    results[config][(method, rate, f"{reading} {pooling}", k)] = pooled_auc(clean[reading], scores,
                                                                                            draws, pool)
    loo = {p: {key: round(r["auc"], 3) for key, r in results[("without", p)].items()} for p in left_out}
    labels = list(configs) + ([WITHOUT_DARK] if DARK_PHOTO in left_out else [])
    blank = dict.fromkeys(("photo_se", "auc_lowest_without_one_photo", "photo_left_out_for_lowest",
                           "auc_highest_without_one_photo", "photo_left_out_for_highest"), "")
    rows = []
    for label in labels:
        source = results[("without", DARK_PHOTO)] if label == WITHOUT_DARK else results[label]
        one = {key[:3]: r["auc"] for key, r in source.items() if key[3] == 1}
        for key, r in source.items():
            method, rate, detector, k = key
            row = {"pictures_used": label, "method": method, "bits_per_colour_value": rate, "detector": detector,
                   "pictures": k, "auc": round(r["auc"], 3), "split_auc_q05": round(r["split_auc_q05"], 3),
                   "split_auc_q95": round(r["split_auc_q95"], 3), **blank}
            if label == ALL_TILES and loo and all(key in loo[p] for p in loo):
                row.update(jackknife({p: loo[p][key] for p in loo}))
            row["auc_if_independent"] = round(independent_auc(round(one[key[:3]], 3), k), 3)
            rows.append(row)
    return rows, loo, room[ALL_TILES]


def leave_one_out_table(loo: dict) -> list[dict]:
    """The leave-one-photo-out AUCs, one row per photo left out, method, message size and detector."""
    table = []
    for photo, aucs in loo.items():
        for combo in dict.fromkeys(key[:3] for key in aucs):
            row = {"photo_left_out": photo, "method": combo[0], "bits_per_colour_value": combo[1], "detector": combo[2]}
            row.update({f"auc_{k}_pictures": aucs[(*combo, k)] for k in POOL_SIZES if (*combo, k) in aucs})
            table.append(row)
    return table


def needed_table(rows: list[dict], loo: dict | None = None) -> list[dict]:
    """How many pictures before the sender is caught, measured, by the square root law, and (for all
    tiles) the fewest and most pictures needed when one photo is left out."""
    table = []
    for label in dict.fromkeys(r["pictures_used"] for r in rows):
        for method in POOL_METHODS:
            for rate in POOL_RATES:
                for detector in POOL_DETECTORS:
                    group = {r["pictures"]: r for r in rows if (r["pictures_used"], r["method"],
                             r["bits_per_colour_value"], r["detector"]) == (label, method, rate, detector)}
                    if not group:
                        continue
                    aucs = {k: r["auc"] for k, r in group.items()}
                    last = group[max(group)]
                    row = {"pictures_used": label, "method": method, "bits_per_colour_value": rate,
                           "hidden_bits_per_value_colour_tile": round(hidden_rate(3 * POOL_TILE ** 2, rate), 4),
                           "hidden_bits_per_value_grey_tile": round(hidden_rate(POOL_TILE ** 2, rate), 4),
                           "detector": detector, "auc_one_picture": aucs[min(aucs)], "largest_pool": max(aucs),
                           "auc_largest_pool": last["auc"], "photo_se_largest_pool": last["photo_se"],
                           "auc_largest_pool_if_independent": last["auc_if_independent"]}
                    for target in TARGETS:
                        row[f"pictures_for_auc_{target:g}"] = pictures_needed(aucs, target)
                        row[f"pictures_for_auc_{target:g}_if_independent"] = pictures_needed_if_independent(aucs[1], target)
                    if loo and label == ALL_TILES:
                        needs = [pictures_needed({key[3]: auc for key, auc in by_photo.items()
                                                  if key[:3] == (method, rate, detector)}, TARGETS[-1])
                                 for by_photo in loo.values()]
                        row[f"pictures_for_auc_{TARGETS[-1]:g}_fewest_without_one_photo"] = min(needs, key=_needed_upper)
                        row[f"pictures_for_auc_{TARGETS[-1]:g}_most_without_one_photo"] = max(needs, key=_needed_upper)
                    table.append(row)
    return table


def sign_flip_aucs(clean_scores: np.ndarray, stego_scores: np.ndarray, draws, pool=np.mean,
                   rng: np.random.Generator | None = None, count: int = NULL_DRAWS) -> np.ndarray:
    """Pooled AUCs when each tile's shift (stego minus clean) gets a random sign: the same tiles and the
    same sizes of change, but no direction. That is what the design gives when nothing systematic is hidden."""
    rng = rng or np.random.default_rng()
    clean_pools, stego_pools = draws
    clean_pooled = pooled_scores(clean_scores, clean_pools, pool)
    size = np.abs(stego_scores - clean_scores)
    return np.array([split_aucs(clean_pooled, pooled_scores(clean_scores + size * rng.choice((-1.0, 1.0), size.size),
                                                            stego_pools, pool)).mean() for _ in range(count)])


def sign_flip_table(tile_photos: list[str], clean: dict, stego: dict, rng: np.random.Generator,
                    k: int = max(POOL_SIZES), split_count: int = NULL_SPLITS, count: int = NULL_DRAWS) -> list[dict]:
    """Fisher's randomisation test of every pooled AUC at k pictures (on its own `split_count` splits):
    the real AUC, the 5% to 95% range with random signs, and the p-value (share of those that reach it)."""
    draws = pool_draws(photo_splits(tile_photos, split_count, rng), k, rng)
    table = []
    for (method, rate, reading), scores in stego.items():
        for pooling, pool in POOLINGS.items():
            real = pooled_auc(clean[reading], scores, draws, pool)["auc"]
            null = sign_flip_aucs(clean[reading], scores, draws, pool, rng, count)
            table.append({"method": method, "bits_per_colour_value": rate, "detector": f"{reading} {pooling}",
                          "pictures": k, "auc": round(real, 3),
                          "auc_with_random_signs_q05": round(float(np.quantile(null, 0.05)), 3),
                          "auc_with_random_signs_q95": round(float(np.quantile(null, 0.95)), 3),
                          "p_value": round((1 + int((null >= real).sum())) / (count + 1), 3)})
    return table


def shift_table(names: list[str], clean: dict, stego: dict) -> list[dict]:
    """Paired sign tests: on how many tiles, and on how many photos (median of their tiles), does a reading
    go up with the hidden data? Two-sided binomial p-values; tiles with no change at all are left out."""
    photos = np.array([steganalysis.photo_of(n) for n in names])
    table = []
    for (method, rate, reading), scores in stego.items():
        shift = scores - clean[reading]
        moved = shift[shift != 0]
        up = int((moved > 0).sum())
        by_photo = np.array([np.median(shift[photos == p]) for p in sorted(set(photos))])
        photos_up = int((by_photo > 0).sum())
        table.append({"method": method, "bits_per_colour_value": rate, "reading": reading,
                      "mean_shift": round(float(shift.mean()), 4), "median_shift": round(float(np.median(shift)), 4),
                      "tiles": int(moved.size), "tiles_higher": up, "p_value_tiles": round(binomtest(up, moved.size).pvalue, 4),
                      "photos": int(by_photo.size), "photos_higher": photos_up,
                      "p_value_photos": round(binomtest(photos_up, int((by_photo != 0).sum())).pvalue, 4)})
    return table


def boundary_table(tiles: dict[str, np.ndarray], names: list[str], clean: dict, stego: dict, changes: dict) -> list[dict]:
    """Where the ±1 methods leak: changes made at 0 or 255, and the WS shift (stego minus clean) as mean,
    median, number of tiles above LEAK and largest, for the tiles with pure black or white areas photo by
    photo, all together, and for the other tiles."""
    saturated = np.array([saturation(tiles[n]) >= SATURATED for n in names])
    photo = np.array([steganalysis.photo_of(n) for n in names])
    label = f"at least {SATURATED:.0%} of values at 0 or 255"
    groups = [(f"{p}: tiles with {label}", saturated & (photo == p)) for p in dict.fromkeys(photo[saturated])]
    groups += [(f"all tiles with {label}", saturated), ("the other tiles", ~saturated)]
    bits = np.array([8 * OVERHEAD] * len(names))
    table = []
    for method in (FLIPS, SAFE, NO_FORCED):
        for rate in POOL_RATES:
            changed, at_edge = changes[(method, rate)]
            shift = stego[(method, rate, "WS")] - clean["WS"]
            hidden = bits + np.array([8 * hardening.message_bytes(tiles[n], rate) for n in names])
            for title, keep in groups:
                worst = int(np.flatnonzero(keep)[shift[keep].argmax()])
                table.append({"method": method, "bits_per_colour_value": rate, "tiles": title,
                              "tile_count": int(keep.sum()),
                              "share_of_changes_at_0_or_255": round(float(at_edge[keep].sum() / changed[keep].sum()), 4),
                              "mean_ws_shift": round(float(shift[keep].mean()), 4),
                              "median_ws_shift": round(float(np.median(shift[keep])), 4),
                              f"tiles_with_ws_shift_above_{LEAK:g}": int((shift[keep] > LEAK).sum()),
                              f"tiles_with_ws_shift_below_-{LEAK:g}": int((shift[keep] < -LEAK).sum()),
                              "largest_ws_shift": round(float(shift[worst]), 4), "largest_shift_tile": names[worst],
                              "changes_per_hidden_bit": round(float(changed[keep].sum() / hidden[keep].sum()), 4)})
    return table


def leak_tiles(tiles: dict[str, np.ndarray], names: list[str], clean: dict, stego: dict, changes: dict,
               rate: float = 0.05) -> list[dict]:
    """One row per tile: how much of it is pure black or white, how much of its emptiest channel WS can
    weigh, and its WS shift with each method (stego minus clean) at `rate`."""
    rows = []
    for i, name in enumerate(names):
        row = {"tile": name, "photo": steganalysis.photo_of(name), "share_at_0_or_255": round(saturation(tiles[name]), 4),
               "share_ws_can_weigh_in_emptiest_channel": round(ws_readable_share(tiles[name]), 4),
               "clean_ws": round(float(clean["WS"][i]), 4)}
        for method in (FLIPS, SAFE, NO_FORCED):
            changed, at_edge = changes[(method, rate)]
            row[f"ws_shift {method}"] = round(float(stego[(method, rate, "WS")][i] - clean["WS"][i]), 4)
            row[f"changes_at_0_or_255 {method}"] = round(float(at_edge[i] / changed[i]), 4)
        rows.append(row)
    return rows


def spread_plan() -> list[dict]:
    """The spreading test. The total hidden data, header included, is fixed (in pictures' worth at the
    first SPREAD_RATES); each step says how many pictures carry data, at which hidden rate, and how
    many pictures the attacker sees."""
    plan = []
    for total in SPREAD_TOTALS:
        for rate in SPREAD_RATES:
            k = int(round(total * SPREAD_RATES[0] / rate))
            plan.append({"setting": ONLY_DATA, "total": total, "pictures_with_data": k, "pictures_seen": k, "rate": rate})
    for rate in SPREAD_RATES:
        k = int(round(BATCH_TOTAL * SPREAD_RATES[0] / rate))
        plan.append({"setting": FIXED_BATCH, "total": BATCH_TOTAL, "pictures_with_data": k, "pictures_seen": BATCH,
                     "rate": rate})
    return plan


def spreading_detection(tile_photos: list[str], clean: dict, stego: dict, rng: np.random.Generator,
                        leave_one_out: bool = True, split_count: int = SPLITS, pools: int = POOLS_PER_SIDE) -> list[dict]:
    """Pooled WS AUC for every step of spread_plan() (stego keyed by HIDDEN rate), with the photo-level
    error, and what the mean would give if the pictures were independent and the reading grew in
    proportion to the hidden data: Phi(z_0 x sqrt(K_0 / K)) when the attacker sees only the K pictures
    with data (K_0 = the fewest pictures for that total), and no change at all for a fixed batch."""
    plan = spread_plan()
    configs, left_out = _photo_configs(tile_photos, None, leave_one_out)
    splits = photo_splits(tile_photos, split_count, rng)
    sides = side_masks(splits, len(tile_photos))
    every = {**configs, **{("without", p): m for p, m in left_out.items()}}
    room = {c: int((sides & m).sum(axis=2).min()) for c, m in every.items()}
    if max(step["pictures_seen"] for step in plan) > room[ALL_TILES]:
        raise ValueError(f"a side has only {room[ALL_TILES]} tiles, too few for the spreading test")
    results: dict = {}
    for seen in sorted({step["pictures_seen"] for step in plan}):
        keys = pool_keys(split_count, len(tile_photos), rng, pools)
        for config, mask in every.items():
            if seen > room[config]:
                continue
            draws = draws_from_keys(keys, sides, seen, mask)
            for i, step in enumerate(plan):
                if step["pictures_seen"] != seen:
                    continue
                for method in POOL_METHODS:
                    for pooling, pool in POOLINGS.items():
                        results[(config, i, method, pooling)] = round(pooled_auc(
                            clean["WS"], stego[(method, step["rate"], "WS")], draws, pool,
                            used=step["pictures_with_data"])["auc"], 3)
    normal = statistics.NormalDist()
    rows = []
    for method in POOL_METHODS:
        for i, step in enumerate(plan):
            first = next(j for j, s in enumerate(plan) if (s["setting"], s["total"]) == (step["setting"], step["total"]))
            worth = "pictures'" if step["total"] > 1 else "picture's"
            row = {"setting": step["setting"], "method": method,
                   "total_hidden": f"{step['total']} {worth} worth at {SPREAD_RATES[0]:g}",
                   "pictures_with_data": step["pictures_with_data"], "pictures_seen": step["pictures_seen"],
                   "hidden_bits_per_value_per_picture": step["rate"],
                   "message_bytes_colour_tile": int(step["rate"] * 3 * POOL_TILE ** 2 / 8) - OVERHEAD,
                   "message_bytes_grey_tile": int(step["rate"] * POOL_TILE ** 2 / 8) - OVERHEAD}
            for pooling in POOLINGS:
                row[f"auc_ws_{pooling}"] = results[(ALL_TILES, i, method, pooling)]
                if left_out:
                    without = {p: results.get((("without", p), i, method, pooling)) for p in left_out}
                    row[f"photo_se_ws_{pooling}"] = (jackknife(without)["photo_se"]
                                                     if None not in without.values() else "")
                if pooling == "mean":
                    base = min(max(results[(ALL_TILES, first, method, "mean")], 1e-9), 1 - 1e-9)
                    scale = (np.sqrt(plan[first]["pictures_with_data"] / step["pictures_with_data"])
                             if step["setting"] == ONLY_DATA else 1.0)
                    row["auc_ws_mean_if_independent"] = round(normal.cdf(normal.inv_cdf(base) * scale), 3)
            rows.append(row)
    return rows


# =================================================================== charts

def _colours() -> dict[str, str]:
    import charts

    return {LSB: "#1baf7a", FLIPS: charts.ORANGE, SAFE: charts.BLUE, NO_FORCED: charts.BLUE}


def _panels(count: int, title: str, subtitle: str, rows: int = 1, width: float = 14, height: float = 4.9,
            sharey: bool = True):
    """A row (or grid) of panels in the house chart style, sharing the y axis."""
    import matplotlib.pyplot as plt

    import charts

    figure, panels = plt.subplots(rows, count, figsize=(width, height), dpi=160, sharey=sharey, squeeze=False)
    figure.patch.set_facecolor(charts.SURFACE)
    figure.suptitle(title, x=0.015, y=0.98, ha="left", va="top", fontsize=12.5, fontweight="bold", color=charts.INK)
    figure.text(0.015, 1 - 0.095 * 4.9 / height, subtitle, ha="left", va="top", fontsize=9.5, color=charts.INK_SECONDARY)
    panels = panels[0] if rows == 1 else panels
    for axes in np.ravel(panels):
        axes.set_facecolor(charts.SURFACE)
        for side in ("top", "right"):
            axes.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            axes.spines[side].set_color(charts.AXIS)
        axes.grid(axis="y", color=charts.GRID, linewidth=0.8)
        axes.set_axisbelow(True)
        axes.tick_params(colors=charts.INK_MUTED, labelsize=9, length=0)
    return figure, panels


def _legend_below(figure, axes, columns: int, handlelength: float = 2.4):
    import charts

    handles, labels = axes.get_legend_handles_labels()
    box = figure.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.0), ncol=columns, frameon=False,
                        fontsize=9.5, handlelength=handlelength)
    for text in box.get_texts():
        text.set_color(charts.INK_SECONDARY)


def size_chart(rows: list[dict], clean: dict[str, dict]):
    import charts

    colours = _colours()
    colour_tile = next(r for r in rows if r["bits_per_colour_value"] == 0.1 and not r["black_and_white"])
    figure, panels = _panels(len(ESTIMATORS), "The estimators size plain LSB about right, the team's flips at about half, "
                             "and safe ±1 at nearly nothing",
                             f"Estimated against true hidden size on {len(clean)} photo tiles of 256 x 256: median, band = "
                             "middle half of the tiles, point at 0 = clean reading. A message of 0.1 bits per value is "
                             f"{colour_tile['message_bytes']:,} bytes in a colour tile ({colour_tile['true_hidden_bytes']:,} "
                             "with the header)")
    top = max(SIZE_RATES) * 1.12
    clean_point = {e: (statistics.median(r[e] for r in clean.values()),
                       *np.quantile([r[e] for r in clean.values()], [0.25, 0.75])) for e in ESTIMATORS}
    for axes, estimator in zip(panels, ESTIMATORS):
        axes.plot([0, top], [0, top], color=charts.INK_MUTED, linewidth=1, linestyle=(0, (4, 3)),
                  label="Estimate = true size")
        axes.plot([0, top], [0, MATRIX_SHARE * top], color=charts.INK_MUTED, linewidth=1.2, linestyle=(0, (1, 2)),
                  label="7/12 of the true size (flips with matrix embedding, in theory)")
        for method in METHODS:
            x, (y, low, high) = [0.0], [[v] for v in clean_point[estimator]]
            for rate in SIZE_RATES:
                group = [r for r in rows if r["method"] == method and r["bits_per_colour_value"] == rate]
                shares = [r[f"{estimator} stego"] for r in group]
                x.append(statistics.median(8 * r["true_hidden_bytes"] / r["colour_values"] for r in group))
                y.append(statistics.median(shares))
                low.append(np.quantile(shares, 0.25))
                high.append(np.quantile(shares, 0.75))
            axes.fill_between(x, low, high, color=colours[method], alpha=0.13, linewidth=0)
            charts.line(axes, x, y, colours[method], method)
        axes.set_xlim(-0.005, top)
        axes.set_ylim(-0.03, max(SIZE_RATES) * 1.3)
        axes.set_title(estimator, fontsize=10.5, color=charts.INK, loc="left")
        axes.set_xlabel("True hidden size (bits per colour value)", fontsize=9, color=charts.INK_SECONDARY)
    panels[0].set_ylabel("Estimated size (bits per colour value)", fontsize=9.5, color=charts.INK_SECONDARY)
    _legend_below(figure, panels[0], 3)
    figure.subplots_adjust(top=0.80, left=0.06, right=0.99, bottom=0.25, wspace=0.08)
    return charts.save(figure, common.RESULTS / "size_estimate.png")


def pooled_chart(rows: list[dict], tile_count: int, reading: str = "WS"):
    import charts

    colours = _colours()
    figure, grid = _panels(len(POOL_RATES), "Pooling a sender's pictures catches the team's flips, the median far sooner "
                           "than the mean; safe ±1 stays near guessing",
                           f"AUC of the {reading} readings of K pictures from one sender, pooled by mean (top) or median "
                           f"(bottom); {tile_count} tiles of 128 x 128, clean and stego from different photos.\n"
                           "Band = ±1 photo-level standard error (each photo left out in turn); dotted = square root law "
                           "prediction from one picture",
                           rows=len(POOLINGS), height=8.9)

    def points(method, rate, detector):
        return [r for r in rows if (r["pictures_used"], r["method"], r["bits_per_colour_value"], r["detector"])
                == (ALL_TILES, method, rate, detector)]

    for panels, pooling in zip(grid, POOLINGS):
        detector = f"{reading} {pooling}"
        for axes, rate in zip(panels, POOL_RATES):
            for method in POOL_METHODS:
                measured = points(method, rate, detector)
                k = [r["pictures"] for r in measured]
                auc = np.array([r["auc"] for r in measured])
                if measured[0]["photo_se"] != "":
                    error = np.array([r["photo_se"] for r in measured], dtype=float)
                    axes.fill_between(k, auc - error, auc + error, color=colours[method],
                                      alpha=0.06 if method == NO_FORCED else 0.12, linewidth=0)
                if method == NO_FORCED:
                    axes.plot(k, auc, color=colours[method], linewidth=1.8, linestyle=(0, (3, 1.6)), marker="o",
                              markersize=5, markerfacecolor=charts.SURFACE, markeredgecolor=colours[method], label=method)
                    continue
                charts.line(axes, k, auc, colours[method], method)
                axes.plot(k, [r["auc_if_independent"] for r in measured], color=colours[method], linewidth=1.2,
                          linestyle=(0, (1, 2)))
            axes.plot([], [], color=charts.INK_MUTED, linewidth=1.2, linestyle=(0, (1, 2)),
                      label="If the pictures were independent (square root law)")
            axes.axhline(0.5, color=charts.AXIS, linewidth=0.8)
            axes.axhline(0.9, color=charts.INK_MUTED, linewidth=0.8, linestyle=(0, (4, 3)))
            axes.set_xscale("log")
            axes.set_xticks(POOL_SIZES, [str(k) for k in POOL_SIZES])
            axes.minorticks_off()
            axes.set_ylim(0.3, 1.02)
            axes.set_title(f"{pooling.capitalize()} of K pictures, message of {rate:g} bits per colour value",
                           fontsize=10.5, color=charts.INK, loc="left")
        panels[0].text(1.0, 0.905, "AUC 0.9", fontsize=8.5, color=charts.INK_MUTED, va="bottom")
        panels[0].set_ylabel("Detection AUC", fontsize=9.5, color=charts.INK_SECONDARY)
    for axes in grid[-1]:
        axes.set_xlabel("Pictures from one sender, K (log scale)", fontsize=9, color=charts.INK_SECONDARY)
    _legend_below(figure, grid[0][0], 3, handlelength=3.6)
    figure.subplots_adjust(top=0.86, left=0.06, right=0.99, bottom=0.13, wspace=0.08, hspace=0.3)
    return charts.save(figure, common.RESULTS / "pooled_detection.png")


def leak_chart(rows: list[dict], rate: float = 0.05):
    """WS shift of every tile against how much of its emptiest channel WS can weigh, safe ±1 and the fix."""
    import charts

    figure, panels = _panels(2, "The ±1 leak sits in channels that WS can barely read: black corners of the "
                             f"{DARK_PHOTO} photo",
                             f"WS reading with the message minus the clean reading, all {len(rows)} tiles of 128 x 128, message "
                             f"of {rate:g} bits per colour value. Far left: a channel that is almost entirely 0 or 255.\n"
                             "At the right edge, tiles with no black or white at all: their spread, in both directions, is "
                             "WS's own noise on textured tiles",
                             width=12, height=5.6)
    for axes, method in zip(panels, (SAFE, NO_FORCED)):
        for dark, colour, label in ((False, charts.BLUE, "Tiles of the other 14 photos"),
                                    (True, charts.ORANGE, f"Tiles of the {DARK_PHOTO} photo")):
            group = [r for r in rows if (r["photo"] == DARK_PHOTO) == dark]
            axes.scatter([max(r["share_ws_can_weigh_in_emptiest_channel"], 1e-3) for r in group],
                         [r[f"ws_shift {method}"] for r in group], s=22, color=colour, alpha=0.75, linewidths=0,
                         label=label)
        for r in [r for r in rows if r["photo"] == DARK_PHOTO and r[f"ws_shift {method}"] > LEAK
                  and r["share_ws_can_weigh_in_emptiest_channel"] < 0.1]:
            axes.annotate(r["tile"], (max(r["share_ws_can_weigh_in_emptiest_channel"], 1e-3), r[f"ws_shift {method}"]),
                          xytext=(6, -3), textcoords="offset points", fontsize=8.5, color=charts.INK_SECONDARY)
        axes.axhline(0, color=charts.AXIS, linewidth=0.8)
        axes.axhline(LEAK, color=charts.INK_MUTED, linewidth=0.8, linestyle=(0, (4, 3)))
        axes.set_xscale("log")
        axes.set_xticks([1e-3, 1e-2, 1e-1, 1], ["0.001 or less", "0.01", "0.1", "1"])
        axes.minorticks_off()
        axes.set_xlim(8e-4, 1.6)
        axes.set_title(method, fontsize=10.5, color=charts.INK, loc="left")
        axes.set_xlabel("Share of values WS can weigh (not 0 or 255) in the emptiest channel (log scale)",
                        fontsize=9, color=charts.INK_SECONDARY)
    panels[0].text(1.0e-3, LEAK + 0.01, f"shift {LEAK:g}", fontsize=8.5, color=charts.INK_MUTED, va="bottom")
    panels[0].set_ylabel("WS shift (stego minus clean)", fontsize=9.5, color=charts.INK_SECONDARY)
    _legend_below(figure, panels[0], 2)
    figure.subplots_adjust(top=0.79, left=0.07, right=0.99, bottom=0.19, wspace=0.08)
    return charts.save(figure, common.RESULTS / "pooled_leak.png")


# ===================================================================== main

def main():
    rng = np.random.default_rng(SEED)
    refused: list[str] = []

    tiles = steganalysis.photo_tiles()
    print(f"Part 1, message size: {len(tiles)} photo tiles of 256 x 256, {len(METHODS)} methods, "
          f"{len(SIZE_RATES)} message sizes, {len(ESTIMATORS)} estimators.")
    clean = {name: readings(pixels) for name, pixels in tiles.items()}
    rows = size_readings(tiles, clean, rng, refused)
    common.write_table("size_readings", rows)
    bias = bias_table(tiles, clean)
    common.write_table("size_clean_bias", bias)
    common.print_table("Clean reading of each estimator (it should be 0), share of colour values", bias)
    summary = size_summary(rows, clean)
    common.write_table("size_estimate", summary)
    common.print_table("Estimated size / true size (median, and the middle half of the tiles)", summary,
                       ["method", "bits_per_colour_value", "estimator", "true_hidden_bytes_median", "estimated_bytes_median",
                        "ratio_median", "ratio_q25", "ratio_q75", "ratio_after_bias_median", "ratio_in_theory",
                        "changes_per_hidden_bit"])
    saturated = saturation_table(rows)
    common.write_table("size_saturated_tiles", saturated)
    common.print_table("The team's method on tiles with and without pure black or white areas", saturated)
    print("\nChart:", size_chart(rows, clean).name)

    pool = pool_tiles()
    print(f"\nPart 2, pooled steganalysis: {len(pool)} tiles of 128 x 128 spread over "
          f"{len({steganalysis.photo_of(n) for n in pool})} photos, {SPLITS} photo splits, "
          f"{POOLS_PER_SIDE} clean and {POOLS_PER_SIDE} stego pools per split.")
    names, clean_scores, stego_scores, changes = pool_scores(pool, rng, refused)
    photos = [steganalysis.photo_of(n) for n in names]
    keep = np.array([saturation(pool[n]) < SATURATED for n in names])
    pooled, loo, smallest_side = pooled_detection(photos, clean_scores, stego_scores, rng, {UNSATURATED: keep})
    print(f"Smallest half of the photos in any split: {smallest_side} tiles (largest pool: {max(POOL_SIZES)}). "
          f"Careful sender: {int(keep.sum())} tiles with under {SATURATED:.0%} of values at 0 or 255.")
    common.write_table("pooled_detection", pooled)
    common.write_table("pooled_leave_one_out", leave_one_out_table(loo))
    common.print_table("Pooled detection AUC against the number of pictures (WS readings, all tiles)",
                       [r for r in pooled if r["pictures_used"] == ALL_TILES and r["detector"].startswith("WS")],
                       ["method", "bits_per_colour_value", "detector", "pictures", "auc", "split_auc_q05", "split_auc_q95",
                        "photo_se", "auc_lowest_without_one_photo", "photo_left_out_for_lowest", "auc_if_independent"])
    needed = needed_table(pooled, loo)
    common.write_table("pooled_pictures_needed", needed)
    common.print_table("How many pictures before the sender is caught? (all tiles)",
                       [r for r in needed if r["pictures_used"] == ALL_TILES])
    shifts = shift_table(names, clean_scores, stego_scores)
    common.write_table("pooled_shift_test", shifts)
    common.print_table("Does a reading go up at all? Paired sign tests per tile and per photo", shifts)
    null = sign_flip_table(photos, clean_scores, stego_scores, rng)
    common.write_table("pooled_sign_flip_test", null)
    common.print_table(f"Sign-flip test at {max(POOL_SIZES)} pictures ({NULL_SPLITS} splits, {NULL_DRAWS} random signs)",
                       null)
    boundary = boundary_table(pool, names, clean_scores, stego_scores, changes)
    common.write_table("pooled_boundary_check", boundary)
    common.print_table("Where ±1 leaks: changes at 0 or 255 and the WS shift (128 x 128 tiles)", boundary)
    leaks = leak_tiles(pool, names, clean_scores, stego_scores, changes)
    common.write_table("pooled_leak_tiles", leaks)

    _, _, spread_scores, _ = pool_scores(pool, rng, refused, SPREAD_RATES, hidden=True)
    spread = spreading_detection(photos, clean_scores, spread_scores, rng)
    common.write_table("pooled_spreading", spread)
    common.print_table("The same total hidden data (header included), in few pictures or spread over many (pooled WS)",
                       spread)
    print("\nCharts:", pooled_chart(pooled, len(pool)).name, leak_chart(leaks).name)
    print(f"\nPictures refused by embed()'s own check and made again with a new salt: {len(refused)}.")
    print('All tables and charts are in the "results" folder.')


if __name__ == "__main__":
    main()
