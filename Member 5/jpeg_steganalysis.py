"""JPEG steganalysis: can someone tell that a JPEG made by the team's Hide page hides a message?

The detection experiment (steganalysis.py) and the hardening experiment (hardening.py) only attacked
PNG output. The team's JPEG output mode works differently, and nobody had attacked it yet. This script
does, without the password and without the original picture.

How the JPEG mode hides (Member 1's image_stego.py; it is pure Python and NumPy and no longer uses the C
helper support/native/jpegtool.c):
  - Any upload, PNG or JPEG, is decoded first. The brightness (Y) comes from Pillow's YCbCr conversion and
    the colour planes (Cb, Cr) are kept as they are; a black-and-white picture stays grey.
  - In every 8 x 8 block of the brightness, 4 DCT values are used, at positions 10, 17, 11 and 25 of the
    block (row-major): vertical/horizontal frequency (1,2), (2,1), (1,3) and (3,1). They are computed from
    the pixels with the orthonormal DCT that JPEG uses, in DCT units, not read as the stored (quantised)
    whole numbers of the file. Colour is never touched.
  - Each bit is hidden by dithered quantisation index modulation (QIM; Chen and Wornell, "Quantization
    index modulation: a class of provably good methods for digital watermarking and information
    embedding", IEEE Transactions on Information Theory, 2001): the value is moved to the nearest point of
    a grid of spacing 96 (2 x STEP), shifted by a pseudo-random dither and by 48 for a 1 bit. The change is
    anything from -48 to +48, about 24 on average, in a value that is often below 10 in a clean photo. The
    value is REPLACED, not nudged, and that is what makes it survive recompression.
  - The change is put into the pixels with the inverse DCT, the pixels are rounded, and Pillow saves the
    file at quality 98 with full-size colour (subsampling 0). Up to 5 rounds push the rounding error back,
    until every used value read from the file is within 2 of its target.
  - The 43-byte public header is stored 3 times with error correction (2,064 values), the message 2 times.
    A 256 x 256 picture has 4,096 usable values, so even a 10-byte message uses 61% of them.
  - The cover is the file the same code writes when nothing is changed (quality 98, the same colour
    planes), so there is no cover-source mismatch. The reader measures the 4 values on the decoded
    brightness, and so does this experiment; a value counts as changed when it moved by more than 2 DCT
    units (rounding alone moves the others by less).
  - Pillow writes the cover and the stego file with the standard Huffman tables of the JPEG standard
    (ITU-T T.81, 1992, Annex K). The old C helper wrote optimised tables, a fingerprint in the file
    structure; it is still measured here as its own "detector", to show that it is gone.

Detectors (none of them knows the password or has the original):
  RS, SPA, WS          The pixel detectors of detect.py, run on the decoded JPEG. They look for last-bit
                       flips, which this mode does not make, so they are expected to fail.
  Calibration          Fridrich, Goljan and Hogea, "Steganalysis of JPEG images: breaking the F5 algorithm",
                       Information Hiding 2002; Fridrich, "Feature-based steganalysis for JPEG images and its
                       implications for future design of steganographic schemes", Information Hiding 2004.
                       Decompress the picture, crop 4 pixels on each side and compress it again with the same
                       quantisation tables. The crop moves the 8 x 8 grid by half a block, so the hidden
                       changes no longer line up with the blocks. For a clean JPEG the result is a good
                       estimate of the picture itself. For a stego JPEG with changes this large, much of the
                       change leaks into the calibrated version too (measured in jpeg_calibration.csv; see
                       also Kodovsky and Fridrich, "Calibration revisited", ACM Multimedia and Security
                       Workshop 2009), but the picture and its calibrated version still differ in shape,
                       and that difference is what the detectors below measure.
    Calibrated blockiness  Sum of the jumps across 8 x 8 block borders, picture minus calibrated version.
                       Blind: it does not know which coefficients are used.
    Mode map           For each of the 64 DCT modes, log((1 + variance in the picture) / (1 + variance in
                       the calibrated version)). "Highest mode" scores the largest of the 63 AC modes and is
                       blind. "Top 4" scores the mean of the 4 highest AC modes: it knows HOW MANY modes the
                       team uses, but not which. The map also shows WHERE the message is (jpeg_mode_map.png).
    Calibrated histogram   L1 distance between the histograms of the 4 used coefficients in the picture and
                       in its calibrated version (knows which 4 coefficients are used).
    Payload estimate   The F5 attack's idea (Fridrich, Goljan and Hogea, 2002) adapted to QIM: the stego
                       histogram is modelled as (1 - b) x reference + b x (reference spread by the QIM
                       change), and b, the share of used coefficients that carry hidden bits, is found by
                       least squares, with the calibrated histogram as the reference. Knows the 4
                       coefficients and the step size (public in the code). The same model with the true
                       cover as the reference is run as a check of the model itself.
    Fisher discriminant    Fisher's linear discriminant (Fisher, "The use of multiple measurements in
                       taxonomic problems", Annals of Eugenics, 1936) on calibrated features, tested by
                       leave-one-photo-out cross-validation: all tiles of one photo, clean and stego, are
                       always on the same side, so it never sees the test photo while learning. One version
                       uses 6 features, 3 of which know the 4 coefficients and the step; the blind version
                       uses only blockiness, squared blockiness and the highest mode. Both are trained
                       separately for each message size, so they assume the size is known.
  Optimised Huffman tables  1 if the file's Huffman tables are not the standard ones. It reads the file
                       structure, not the picture.
  Our own format       image_stego.extract(): the public header makes every such JPEG "found" anyway.

Uncertainty: the 51 tiles come from only 15 photos, and tiles of one photo are alike. So each AUC and
catch rate gets a 95% interval from a photo-level bootstrap (Efron, "Bootstrap methods: another look at
the jackknife", Annals of Statistics, 1979): the photos, not the tiles, are drawn again with
replacement, and a tile's clean and stego versions are always drawn together. Each embed() draws a random
salt (it picks the route of the message); here the salts come from seeded generators, so a run can be
repeated exactly, and jpeg_salt_spread.csv shows how much the results move with 4 other salt seeds.

Further experiments:
  - Re-saved at quality 85 (what an app might do; the message survives): is the trace still there?
  - 13 larger tiles of 512 x 512 (10 photos), where the header is only 13% of the usable coefficients.
  - The same messages in the PNG mode, with the team's flips and with safe +-1 (hardening.py).
  - Robustness against detectability: the same code with smaller and larger STEP values, on the
    256 x 256 tiles and on the 512 x 512 tiles.

Pictures: the 51 photo tiles of 256 x 256 used by the detection experiment. Messages: 10 bytes, and 25%,
50% and 100% of the JPEG capacity (59 bytes at 256 x 256 without a password). Metric: AUC (0.5 = guessing,
1.0 = always caught) and the share caught when at most 5% of clean pictures are wrongly flagged. The
detector settings (crop 4, bins of 4, range 64, ridge 0.01, top 4) were chosen on these same tiles; there
is no separate held-out set of photos.

Run from the "Member 5" folder (needs scikit-image):
    python jpeg_steganalysis.py
Tables and charts are saved in the "results" folder with names starting with jpeg_.
"""
from __future__ import annotations

import io
from contextlib import contextmanager
from functools import lru_cache
from unittest import mock

import numpy as np
from PIL import Image, JpegImagePlugin

import common
from common import image_stego, to_bytes, to_image
from detect import rs_estimate, spa_estimate, ws_estimate

SEED = 1717                        # messages and the ±1 choices
SALT_SEED = 455                    # the salts embed() draws (they pick the route)
SPREAD_SEEDS = (1, 2, 3, 4)        # 4 more salt seeds, to show how much a result moves between runs
BOOTSTRAP_DRAWS = 1000
BOOTSTRAP_SEED = 17
USED_MODES = (10, 17, 11, 25)      # positions in the 8 x 8 block (row-major), in the order of image_stego
CHANGED = 2.0                      # a used value "changed" when it moved by more than this (DCT units)
CROP = 4                           # calibration: pixels cut from each side (half a block)
MIN_SIDE = 3 * 8                   # smallest picture side: 2 whole blocks must be left after the crop
HISTOGRAM_LIMIT = 64               # histogram range in DCT units; larger values go in the end bins
HISTOGRAM_BIN = 4
MODE_MAP_TOP = 4                   # the "top 4" mode map averages this many AC modes
ROUNDING_ENERGY = 2 * 60 / 12      # change energy per block outside the 4 modes from the decoder's rounding alone
SETTINGS = (f"Hide page output (quality {image_stego.JPEG_QUALITY})", "Re-saved at quality 85")
RESAVE_QUALITY = 85
LARGE_TILE = 512                   # a second, smaller set of larger pictures: the header is a smaller share
LARGE = f"Hide page output, {LARGE_TILE} x {LARGE_TILE} tiles"
SMALL = "Hide page output, 256 x 256 tiles"
SIZES = ("10 bytes", "25% of capacity", "50% of capacity", "100% of capacity")
STEPS = (4, 8, 16, 32, 48)         # step sizes for the trade-off; 48 is the team's STEP
SURVIVAL_QUALITIES = (95, 85, 75, 60, 40)
HISTOGRAM_TILE = "astronaut-00"    # the tile drawn in jpeg_histogram.png
PNG_MODES = ("PNG mode, team's flips", "PNG mode, safe ±1")

RS, SPA, WS = "RS analysis", "SPA", "WS"
BLOCKINESS = "Calibrated blockiness"
SQUARED = "Blockiness, squared jumps"
MODE_PEAK = "Mode map, highest mode"
MODE_MAP = "Mode map, top 4"
VARIANCE = "Variance of the 4 modes"
HISTOGRAM = "Calibrated histogram"
PAYLOAD = "Payload estimate"
FISHER_BLIND = "Fisher, blind features"
FISHER = "Fisher, 6 features"
HUFFMAN = "Optimised Huffman tables"
FORMAT = "Our own format"
FISHER_FEATURES = (HISTOGRAM, PAYLOAD, BLOCKINESS, SQUARED, VARIANCE, MODE_MAP)
BLIND_FEATURES = (BLOCKINESS, SQUARED, MODE_PEAK)
LEARNED = {FISHER_BLIND: BLIND_FEATURES, FISHER: FISHER_FEATURES}
DETECTORS = (RS, SPA, WS, BLOCKINESS, MODE_PEAK, MODE_MAP, HISTOGRAM, PAYLOAD, FISHER_BLIND, FISHER,
             HUFFMAN, FORMAT)
STATISTICAL = DETECTORS[:-2]       # everything but the two file checks
PER_SIZE = "one discriminant per message size, trained on other photos"
KNOWS = {RS: "nothing (pixel detector)", SPA: "nothing (pixel detector)", WS: "nothing (pixel detector)",
         BLOCKINESS: "nothing (blind)", MODE_PEAK: "nothing (blind)",
         MODE_MAP: "how many modes are used (4), not which", HISTOGRAM: "the 4 coefficients",
         PAYLOAD: "the 4 coefficients and the step",
         FISHER_BLIND: f"nothing (3 blind features); {PER_SIZE}",
         FISHER: f"the 4 coefficients and the step (3 of its 6 features); {PER_SIZE}",
         HUFFMAN: "nothing (file structure, not the picture)", FORMAT: "the team's code (public header)"}


# ==================================================================== JPEG files

@contextmanager
def fixed_salts(rng: np.random.Generator):
    """Inside this block, embed()'s random salt comes from rng, so a run can be repeated exactly. The salt
    only chooses the route through the picture, so the pictures are statistically the same."""
    with mock.patch("os.urandom", side_effect=lambda n: rng.bytes(n)):
        yield


def jpeg_cover(upload: bytes) -> bytes:
    """The JPEG that the team's code writes for this picture when nothing is hidden: Member 1's own
    preparation and writing steps (quality 98, subsampling 0, the picture's own colour planes) with no
    value changed, so it is exactly the file a message would be hidden in."""
    codec = image_stego._prepare(upload, "JPEG")[0]
    return codec.render("JPEG")


def used_coefficients(data: bytes) -> tuple[np.ndarray, np.ndarray]:
    """The 4 values per block that the team's JPEG mode uses, measured by Member 1's own reader (the DCT of
    the decoded brightness, in DCT units), as a (blocks, 4) array, and their 4 steps. The reader works on the
    decoded picture, not on the whole numbers stored in the file, so every step is 1 (the functions below
    also accept stored coefficients with their quantisation steps)."""
    codec = image_stego._Jpeg(data)
    return codec.co.reshape(-1, 4).astype(np.float64), np.ones(4, dtype=np.int64)


def quantisation_steps(data: bytes) -> np.ndarray:
    """The 64 quantisation steps of the brightness table of a JPEG file, in row-major order."""
    with Image.open(io.BytesIO(data)) as picture:
        return np.asarray(picture.quantization[0], dtype=np.float64)


def rounding_energy_range(data: bytes) -> tuple[float, float]:
    """Expected change energy per changed block outside the 4 used modes when only rounding is at work.

    At least the decoder's rounding of the two decoded pictures (2 x 60 / 12). At most that plus the
    re-quantisation of the other modes: rounding the changed pixels gives each of them a small random change
    (standard deviation sqrt(1/12), mean size sqrt(2 / pi) x sqrt(1/12) = 0.23), which moves a value stored
    with step q to the next whole step (a change of q) with a chance of up to 0.23 / q, so up to q x 0.23 of
    energy. Textured blocks reach the upper end, smooth blocks (values stuck at 0) the lower one."""
    steps = quantisation_steps(data)
    other = np.ones(64, bool)
    other[list(USED_MODES)] = False
    size = np.sqrt(2 / np.pi) * np.sqrt(1 / 12)
    return ROUNDING_ENERGY, ROUNDING_ENERGY + float(size * steps[other].sum())


def resave(data: bytes, quality: int) -> bytes:
    """Save a JPEG again with Pillow's defaults at this quality (4:2:0 colour), as an app would."""
    return to_bytes(to_image(data).convert("RGB"), "JPEG", quality=quality)


def decoded(data: bytes) -> np.ndarray:
    return np.asarray(to_image(data).convert("RGB"))


def planes(data: bytes) -> np.ndarray:
    """The decoder's own Y, Cb, Cr planes (H x W x 3), or the one grey plane, without converting to RGB."""
    with Image.open(io.BytesIO(data)) as picture:
        if picture.mode == "RGB":
            picture.draft("YCbCr", picture.size)
        return np.asarray(picture).astype(np.float64)


def luminance(data: bytes) -> np.ndarray:
    """The decoder's own brightness plane (Y)."""
    values = planes(data)
    return values[:, :, 0] if values.ndim == 3 else values


def calibrate(data: bytes) -> bytes:
    """Fridrich's calibration: decompress, crop 4 pixels on each side, compress again with the picture's
    own quantisation tables and colour sampling. The 8 x 8 grid moves by half a block."""
    with Image.open(io.BytesIO(data)) as picture:
        width, height = picture.size
        if min(width, height) < MIN_SIDE:
            raise ValueError(f"calibration needs a picture of at least {MIN_SIDE} x {MIN_SIDE} pixels, "
                             f"not {width} x {height}")
        tables = picture.quantization
        sampling = JpegImagePlugin.get_sampling(picture)
        if picture.mode == "RGB":
            picture.draft("YCbCr", picture.size)      # keep Y, Cb, Cr as decoded: no colour conversion
        picture.load()
        cropped = picture.crop((CROP, CROP, width - CROP, height - CROP))
    return to_bytes(cropped, "JPEG", qtables=tables, subsampling=max(sampling, 0))


_K = np.arange(8)
DCT = np.sqrt(np.where(_K[:, None] == 0, 1 / 8, 2 / 8)) * np.cos(np.pi * (2 * _K[None, :] + 1) * _K[:, None] / 16)


def _blocks(plane: np.ndarray) -> np.ndarray:
    height, width = plane.shape[0] // 8 * 8, plane.shape[1] // 8 * 8
    return plane[:height, :width].reshape(height // 8, 8, width // 8, 8).transpose(0, 2, 1, 3)


def block_dct(plane: np.ndarray) -> np.ndarray:
    """The JPEG transform of every 8 x 8 block (orthonormal DCT, values minus 128), as (blocks, 64) in
    row-major order: column 10 is vertical frequency 1, horizontal frequency 2."""
    return np.einsum("uy,abyx,vx->abuv", DCT, _blocks(plane) - 128, DCT).reshape(-1, 64)


def change_outside_used(cover: bytes, stego: bytes) -> dict:
    """Where the change from cover to stego sits, measured on the decoded planes (so it does not trust the
    team's code): are the colour planes identical, and what share of the brightness change energy is in the
    4 used modes, over all blocks and over the blocks with no pixel clipped at 0 or 255? Also the change
    energy in the other 60 modes per unclipped block that changed at all, which rounding alone puts between
    the two ends of rounding_energy_range (each decoded pixel is rounded to a whole number, an error of
    variance 1/12, and the writer's rounded pixels are quantised again)."""
    a, b = planes(cover), planes(stego)
    colour = a.ndim == 2 or np.array_equal(a[:, :, 1:], b[:, :, 1:])
    ya, yb = (a[:, :, 0], b[:, :, 0]) if a.ndim == 3 else (a, b)
    energy = (block_dct(yb) - block_dct(ya)) ** 2
    pixels = np.concatenate([_blocks(ya).reshape(-1, 64), _blocks(yb).reshape(-1, 64)], axis=1)
    clean_blocks = ~((pixels <= 0) | (pixels >= 255)).any(axis=1)
    changed = clean_blocks & (pixels[:, :64] != pixels[:, 64:]).any(axis=1)
    used = np.zeros(64, bool)
    used[list(USED_MODES)] = True

    def share(rows):
        total = rows.sum()
        return float(rows[:, used].sum() / total) if total else 1.0

    return {"colour_identical": bool(colour), "share": share(energy), "share_unclipped": share(energy[clean_blocks]),
            "outside_unclipped": float(energy[changed][:, ~used].sum(axis=1).mean()) if changed.any() else 0.0}


def huffman_tables(data: bytes) -> dict[tuple[int, int], tuple[bytes, bytes]]:
    """Every Huffman table defined in a JPEG file: (class 0 = DC / 1 = AC, table id) -> (the 16 code-length
    counts, the symbols)."""
    tables, at = {}, 2
    while at + 4 <= len(data) and data[at] == 0xFF:
        marker, length = data[at + 1], int.from_bytes(data[at + 2:at + 4], "big")
        if marker == 0xDA:                                          # start of the picture data
            break
        if marker == 0xC4:
            segment, inside = data[at + 4:at + 2 + length], 0
            while inside < len(segment):
                kind, counts = segment[inside], segment[inside + 1:inside + 17]
                symbols = segment[inside + 17:inside + 17 + sum(counts)]
                tables[(kind >> 4, kind & 15)] = (bytes(counts), bytes(symbols))
                inside += 17 + sum(counts)
        at += 2 + length
    return tables


@lru_cache(maxsize=1)
def standard_huffman() -> dict[tuple[int, int], tuple[bytes, bytes]]:
    """The standard tables of the JPEG standard (Annex K), as Pillow writes them by default."""
    return huffman_tables(to_bytes(Image.new("RGB", (16, 16)), "JPEG", quality=95))


def optimised_huffman(data: bytes) -> float:
    """1 if any Huffman table of the file is not the standard one of the same class and id, else 0."""
    standard = standard_huffman()
    return float(any(standard.get(key) != table for key, table in huffman_tables(data).items()))


# ===================================================================== detectors

def blockiness(plane: np.ndarray, power: int = 1) -> float:
    """Fridrich's blockiness B: mean |jump|^power between the pixels on the two sides of every 8 x 8
    block border, across and down."""
    rows = np.abs(plane[7:-1:8, :] - plane[8::8, :]) ** power
    columns = np.abs(plane[:, 7:-1:8] - plane[:, 8::8]) ** power
    return float((rows.sum() + columns.sum()) / (rows.size + columns.size))


def mode_map(picture: np.ndarray, calibrated: np.ndarray) -> np.ndarray:
    """log((1 + variance) / (1 + calibrated variance)) of each of the 64 DCT modes, each plane on its own
    8 x 8 grid. Near 0 for a clean photo; hidden changes raise the used modes."""
    return np.log1p(block_dct(picture).var(axis=0)) - np.log1p(block_dct(calibrated).var(axis=0))


def mode_map_score(modes: np.ndarray, top: int = 1) -> float:
    """Mean of the `top` highest AC modes of a mode map (the DC mode, average brightness, is left out)."""
    return float(np.sort(np.asarray(modes)[1:])[-top:].mean())


def histogram_distance(picture: np.ndarray, calibrated: np.ndarray, steps: np.ndarray) -> float:
    """Sum over the 4 used coefficients of the L1 distance between their normalised histograms (in DCT
    units, bins of 4): 0 for identical histograms, 8 for histograms with no bin in common."""
    edges = np.arange(-HISTOGRAM_LIMIT - HISTOGRAM_BIN / 2, HISTOGRAM_LIMIT + HISTOGRAM_BIN, HISTOGRAM_BIN)
    total = 0.0
    for k in range(4):
        a = np.histogram(np.clip(picture[:, k] * steps[k], -HISTOGRAM_LIMIT, HISTOGRAM_LIMIT), edges)[0]
        b = np.histogram(np.clip(calibrated[:, k] * steps[k], -HISTOGRAM_LIMIT, HISTOGRAM_LIMIT), edges)[0]
        total += float(np.abs(a / a.sum() - b / b.sum()).sum())
    return total


def change_kernel(q: int, step: int) -> tuple[np.ndarray, np.ndarray]:
    """How the team's write step moves a value read in steps of q, for a random dither and bit: the new
    value minus the old one is anything from -step to step, all equally likely (in DCT units), modelled as
    the whole numbers from 1 - step to step and rounded to whole steps of q. The team's reader works in DCT
    units, so q is 1 for its values. Returns (shifts, chances)."""
    change = np.arange(1 - step, step + 1)
    shifts, counts = np.unique((2 * change + q) // (2 * q), return_counts=True)
    return shifts, counts / counts.sum()


def payload_estimate(picture: np.ndarray, reference: np.ndarray, steps: np.ndarray, step: int | None = None) -> float:
    """Estimated share of the used coefficients that carry hidden bits (0 = clean, 1 = all of them).

    Model: picture histogram = (1 - b) x reference + b x (reference spread by the QIM change). The reference
    is the calibrated histogram in the detector, or the true cover's histogram as a check of the model.
    b is found by least squares over the 4 coefficients. Values are counted in whole steps (rounded)."""
    step = image_stego.STEP if step is None else step
    numerator = denominator = 0.0

    def counts(values, limit):
        whole = np.rint(np.clip(values, -limit, limit)).astype(np.int64) + limit
        return np.bincount(whole, minlength=2 * limit + 1) / len(values)

    for k in range(4):
        q = int(steps[k])
        limit = 4 * step // q + 64
        h, cover = counts(picture[:, k], limit), counts(reference[:, k], limit)
        shifts, chances = change_kernel(q, step)
        kernel = np.zeros(shifts.max() - shifts.min() + 1)
        kernel[shifts - shifts.min()] = chances
        spread = np.convolve(cover, kernel)[-shifts.min():][:cover.size]
        direction = spread - cover
        numerator += float(np.dot(h - cover, direction))
        denominator += float(np.dot(direction, direction))
    return numerator / denominator if denominator else 0.0


def own_format(data: bytes) -> float:
    """1 if Member 1's reader finds the public header (with or without a password), else 0."""
    try:
        image_stego.extract(data)
    except image_stego.PasswordError:
        return 1.0
    except image_stego.StegoError:
        return 0.0
    return 1.0


def measure(data: bytes, pixel_detectors: bool = True) -> tuple[dict[str, float], np.ndarray]:
    """Every detector's score for one JPEG (higher = more likely hidden data), and its mode map."""
    reference = calibrate(data)
    picture, steps = used_coefficients(data)
    calibrated, _ = used_coefficients(reference)
    y, y_reference = luminance(data), luminance(reference)
    modes = mode_map(y, y_reference)
    spread = np.log1p((picture * steps).var(axis=0)) - np.log1p((calibrated * steps).var(axis=0))
    scores = {
        HISTOGRAM: histogram_distance(picture, calibrated, steps),
        PAYLOAD: payload_estimate(picture, calibrated, steps),
        BLOCKINESS: blockiness(y) - blockiness(y_reference),
        SQUARED: blockiness(y, 2) - blockiness(y_reference, 2),
        VARIANCE: float(spread.mean()),
        MODE_PEAK: mode_map_score(modes),
        MODE_MAP: mode_map_score(modes, MODE_MAP_TOP),
        HUFFMAN: optimised_huffman(data),
        FORMAT: own_format(data),
    }
    if pixel_detectors:
        rgb = decoded(data)
        scores.update({RS: rs_estimate(rgb), SPA: spa_estimate(rgb), WS: ws_estimate(rgb)})
    return scores, modes


# ============================================================ Fisher discriminant

def photo_folds(groups: list[str]):
    """Leave one photo out: for each photo, (training tiles, test tiles). A tile's clean and stego versions
    share its index, so they are always on the same side."""
    groups = np.asarray(groups)
    for photo in dict.fromkeys(groups):
        yield np.flatnonzero(groups != photo), np.flatnonzero(groups == photo)


def fisher_train(clean: np.ndarray, stego: np.ndarray, ridge: float = 0.01):
    """Fisher's linear discriminant on standardised features; returns a function that scores new rows."""
    both = np.vstack([clean, stego])
    centre, scale = both.mean(axis=0), both.std(axis=0) + 1e-12
    a, b = (clean - centre) / scale, (stego - centre) / scale
    within = np.cov(a, rowvar=False) + np.cov(b, rowvar=False) + ridge * np.eye(a.shape[1])
    weights = np.linalg.solve(within, b.mean(axis=0) - a.mean(axis=0))
    return lambda rows: ((np.asarray(rows) - centre) / scale) @ weights


def fisher_scores(clean: np.ndarray, stego: np.ndarray, groups: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """Cross-validated scores: every tile is scored by a discriminant trained on the other photos only."""
    clean_out, stego_out = np.zeros(len(clean)), np.zeros(len(stego))
    for train, test in photo_folds(groups):
        score = fisher_train(clean[train], stego[train])
        clean_out[test], stego_out[test] = score(clean[test]), score(stego[test])
    return clean_out, stego_out


def add_fisher(scores: dict[str, list[dict]], groups: list[str], labels=SIZES) -> None:
    """Add both cross-validated Fisher scores to every stego score dict, and to a copy of the clean ones
    for each size ("Clean/<size>"), since there is one discriminant per message size."""
    for label in labels:
        clean_rows = scores.setdefault(f"Clean/{label}", [dict(r) for r in scores["Clean"]])
        for name, features in LEARNED.items():
            def matrix(rows):
                return np.array([[row[f] for f in features] for row in rows])

            clean_scores, stego_scores = fisher_scores(matrix(scores["Clean"]), matrix(scores[label]), groups)
            for row, value in zip(scores[label], stego_scores):
                row[name] = float(value)
            for row, value in zip(clean_rows, clean_scores):
                row[name] = float(value)


def pair(scores: dict, label: str, detector: str) -> tuple[list[float], list[float]]:
    """The clean and stego scores of one detector for one message size."""
    clean = scores[f"Clean/{label}"] if detector in LEARNED else scores["Clean"]
    return [s[detector] for s in clean], [s[detector] for s in scores[label]]


# =================================================================== uncertainty

def photo_bootstrap(clean, stego, groups, draws: int = BOOTSTRAP_DRAWS, seed: int = BOOTSTRAP_SEED) -> dict:
    """95% intervals of the AUC and of the share caught at 5% false alarms, from drawing the photos (not
    the tiles) again with replacement. clean[i] and stego[i] are the same tile, so they are drawn together."""
    clean, stego = np.asarray(clean, float), np.asarray(stego, float)
    photos, which = np.unique(np.asarray(groups), return_inverse=True)
    members = [np.flatnonzero(which == p) for p in range(len(photos))]
    wins = (stego[:, None] > clean[None, :]) + 0.5 * (stego[:, None] == clean[None, :])
    rng = np.random.default_rng(seed)
    aucs, caught = np.empty(draws), np.empty(draws)
    for d in range(draws):
        rows = np.concatenate([members[p] for p in rng.integers(0, len(photos), len(photos))])
        aucs[d] = wins[np.ix_(rows, rows)].mean()
        caught[d] = np.mean(stego[rows] > np.quantile(clean[rows], 0.95, method="higher"))
    (a_low, a_high), (c_low, c_high) = np.quantile(aucs, [0.025, 0.975]), np.quantile(caught, [0.025, 0.975])
    return {"auc_low": float(a_low), "auc_high": float(a_high), "caught_low": float(c_low), "caught_high": float(c_high)}


def _auc_columns(clean: np.ndarray, stego: np.ndarray) -> np.ndarray:
    difference = stego[:, None, :] - clean[None, :, :]
    return ((difference > 0) + 0.5 * (difference == 0)).mean(axis=(0, 1))


def chance_of_best(clean, stego, draws: int = BOOTSTRAP_DRAWS, seed: int = BOOTSTRAP_SEED) -> float:
    """What "the best of k detectors" reaches by chance: the clean and stego version of each tile are
    swapped at random (all detectors together), and the 95th percentile of the highest AUC is returned.
    clean and stego are (tiles, detectors) arrays."""
    clean, stego = np.asarray(clean, float), np.asarray(stego, float)
    rng = np.random.default_rng(seed)
    best = np.empty(draws)
    for d in range(draws):
        swap = (rng.random(len(clean)) < 0.5)[:, None]
        best[d] = _auc_columns(np.where(swap, stego, clean), np.where(swap, clean, stego)).max()
    return float(np.quantile(best, 0.95))


# =================================================================== experiment

def make_pictures(tiles: dict[str, np.ndarray], rng: np.random.Generator, salts: np.random.Generator) -> list[dict]:
    """For every tile: its PNG, the JPEG cover, and the team's JPEG output for each message size."""
    import steganalysis

    pictures = []
    for name, pixels in tiles.items():
        png = to_bytes(common.Image.fromarray(pixels))
        capacity = image_stego.capacity(png, "JPEG", encrypted=False).max_message_bytes
        lengths = dict(zip(SIZES, (10, capacity // 4, capacity // 2, capacity)))
        messages = {label: rng.integers(0, 256, n, dtype=np.uint8).tobytes() for label, n in lengths.items()}
        with fixed_salts(salts):
            stego = {label: image_stego.embed(png, m, output_format="JPEG").image for label, m in messages.items()}
        pictures.append({"name": name, "photo": steganalysis.photo_of(name), "pixels": pixels, "png": png,
                         "cover": jpeg_cover(png), "capacity": capacity, "messages": messages, "stego": stego})
    return pictures


def designed_share(cover: bytes, message_length: int) -> float:
    """Share of the used coefficients that carry hidden bits: the header plus the message and its CRC."""
    codec = image_stego._Jpeg(cover)
    return (codec.hn + (message_length + 4) * 16 * image_stego.BODY_REPEATS) / codec.slots


def bits_seen_without_dither(stego: bytes, message: bytes) -> float:
    """Share of the hidden bits (header and message, no password) that can be read WITHOUT the dither:
    the team's offset is dither + 48 x bit with a dither below 48, so bit = (value mod 96) >= 48."""
    codec = image_stego._Jpeg(stego)
    header = codec.read(image_stego.HEADER_BYTES, image_stego._HSEED, header=True)
    salt = image_stego._HEADER.unpack(header[:-4])[5]
    route = image_stego._keys(None, salt)[1]
    body = message + image_stego._crc(header + message)
    slots, bits = [], []
    for data, seed, is_header in ((header, image_stego._HSEED, True), (body, route, False)):
        where, _, repeats = codec._route(len(data), seed, is_header)
        slots.append(where)
        bits.append(np.tile(image_stego._ecc_encode(data), repeats))
    where, expected = np.concatenate(slots), np.concatenate(bits)
    values = codec.co[where].astype(np.float64)
    return float(np.mean((np.mod(values, 2 * image_stego.STEP) >= image_stego.STEP) == expected))


def psnr(a: np.ndarray, b: np.ndarray) -> float:
    mse = float(np.mean((a.astype(np.float64) - b) ** 2))
    return float("inf") if mse == 0 else 10 * np.log10(255 ** 2 / mse)


def change_rows(pictures: list[dict], setting: str) -> list[dict]:
    """How much each message changes the JPEG, and where: only the 4 used coefficients of the brightness."""
    rows = []
    for label in SIZES:
        shares, changed, sizes, psnrs, largest, colour, seen, survived = [], [], [], [], 0, 0, [], 0
        energy, energy_unclipped, outside, huffman, expected = [], [], [], 0, []
        for p in pictures:
            stego, message = p["stego"][label], p["messages"][label]
            before, steps = used_coefficients(p["cover"])
            after, _ = used_coefficients(stego)
            moved = np.abs((after - before) * steps) > CHANGED
            expected.append(rounding_energy_range(p["cover"]))
            shares.append(designed_share(p["cover"], len(message)))
            changed.append(moved.mean())
            sizes.append(np.abs((after - before) * steps)[moved].mean())
            clean_rgb, stego_rgb = decoded(p["cover"]), decoded(stego)
            psnrs.append(psnr(clean_rgb, stego_rgb))
            largest = max(largest, int(np.abs(clean_rgb.astype(np.int16) - stego_rgb).max()))
            where = change_outside_used(p["cover"], stego)
            colour += where["colour_identical"]
            energy.append(where["share"])
            energy_unclipped.append(where["share_unclipped"])
            outside.append(where["outside_unclipped"])
            huffman += optimised_huffman(stego) > optimised_huffman(p["cover"])
            seen.append(bits_seen_without_dither(stego, message))
            try:
                survived += image_stego.extract(resave(stego, RESAVE_QUALITY)) == message
            except image_stego.StegoError:
                pass
        rows.append({
            "pictures": setting,
            "message": label,
            "message_bytes": round(float(np.mean([len(p["messages"][label]) for p in pictures])), 1),
            "share_of_used_coefficients_carrying_bits": round(float(np.mean(shares)), 3),
            "share_actually_changed": round(float(np.mean(changed)), 3),
            "mean_change_in_dct_units": round(float(np.mean(sizes)), 1),
            "mean_psnr_vs_jpeg_cover_db": round(float(np.mean(psnrs)), 1),
            "lowest_psnr_db": round(float(np.min(psnrs)), 1),
            "largest_pixel_change": largest,
            "colour_planes_identical": f"{colour} of {len(pictures)}",
            "y_change_energy_in_4_modes_median": round(float(np.median(energy)), 3),
            "y_change_energy_in_4_modes_lowest": round(float(np.min(energy)), 3),
            "same_without_clipped_blocks_lowest": round(float(np.min(energy_unclipped)), 3),
            "energy_outside_per_changed_unclipped_block": round(float(np.mean(outside)), 1),
            "expected_from_rounding_at_least": round(float(np.mean([e[0] for e in expected])), 1),
            "expected_from_rounding_at_most": round(float(np.mean([e[1] for e in expected])), 1),
            "optimised_huffman_in_stego_not_cover": f"{huffman} of {len(pictures)}",
            "bits_readable_without_dither": round(float(np.mean(seen)), 4),
            f"message_read_after_quality_{RESAVE_QUALITY}": f"{survived} of {len(pictures)}",
        })
    return rows


def measure_setting(pictures: list[dict], quality: int | None) -> tuple[dict, dict]:
    """Scores and mode maps of every clean and stego picture, as made (quality None) or re-saved."""
    def file(data):
        return data if quality is None else resave(data, quality)

    scores, maps = {}, {}
    for label in ("Clean",) + SIZES:
        results = [measure(file(p["cover"] if label == "Clean" else p["stego"][label])) for p in pictures]
        scores[label] = [r[0] for r in results]
        maps[label] = np.array([r[1] for r in results])
    return scores, maps


def detection_rows(setting: str, scores: dict, pictures: list[dict]) -> list[dict]:
    import steganalysis

    groups = [p["photo"] for p in pictures]
    rows = []
    for label in SIZES:
        for detector in DETECTORS:
            clean, stego = pair(scores, label, detector)
            interval = photo_bootstrap(clean, stego, groups)
            rows.append({
                "pictures": setting,
                "message": label,
                "message_bytes": round(float(np.mean([len(p["messages"][label]) for p in pictures])), 1),
                "detector": detector,
                "knows": KNOWS[detector],
                "auc": round(steganalysis.auc(clean, stego), 3),
                "auc_low": round(interval["auc_low"], 3),
                "auc_high": round(interval["auc_high"], 3),
                "caught_at_5_percent_false_alarms": round(steganalysis.caught_at_5_percent(clean, stego), 3),
                "caught_low": round(interval["caught_low"], 3),
                "caught_high": round(interval["caught_high"], 3),
                "mean_score_clean": round(float(np.mean(clean)), 4),
                "mean_score_stego": round(float(np.mean(stego)), 4),
            })
    return rows


def tile_rows(scores: dict, pictures: list[dict]) -> list[dict]:
    """Every tile's score from every detector that is not learned (one row per tile and picture)."""
    shown = [d for d in DETECTORS if d not in LEARNED]
    rows = []
    for label in ("Clean",) + SIZES:
        for p, s in zip(pictures, scores[label]):
            rows.append({"tile": p["name"], "photo": p["photo"], "picture": label,
                         **{d: round(float(s[d]), 4) for d in shown}})
    return rows


def payload_rows(scores: dict, pictures: list[dict]) -> list[dict]:
    """The payload estimate against the true share of used coefficients carrying hidden bits, with the
    calibrated reference (the detector) and with the true cover as the reference (a check of the model)."""
    covers = [used_coefficients(p["cover"]) for p in pictures]
    rows = []
    for label in ("Clean",) + SIZES:
        readings = [s[PAYLOAD] for s in scores[label]]
        files = [p["cover"] if label == "Clean" else p["stego"][label] for p in pictures]
        oracle = [payload_estimate(used_coefficients(f)[0], cover, steps) for f, (cover, steps) in zip(files, covers)]
        true = 0.0 if label == "Clean" else float(np.mean([designed_share(p["cover"], len(p["messages"][label]))
                                                            for p in pictures]))
        rows.append({"pictures": "Clean" if label == "Clean" else f"Message of {label}",
                     "true_share": round(true, 3), "median_estimate": round(float(np.median(readings)), 3),
                     "lowest": round(float(np.min(readings)), 3), "highest": round(float(np.max(readings)), 3),
                     "median_with_true_cover_as_reference": round(float(np.median(oracle)), 3),
                     "lowest_with_true_cover": round(float(np.min(oracle)), 3),
                     "highest_with_true_cover": round(float(np.max(oracle)), 3)})
    return rows


def calibration_rows(pictures: list[dict]) -> list[dict]:
    """How well calibration estimates the cover: histogram distances (as in the calibrated histogram
    detector) between the picture, its calibrated version and the true cover, and the mean square of the
    4 used coefficients in each (DCT units squared)."""
    covers = [used_coefficients(p["cover"]) for p in pictures]
    rows = []
    for label in ("Clean", SIZES[0], SIZES[-1]):
        distances = {"picture_to_calibrated": [], "picture_to_cover": [], "calibrated_to_cover": []}
        squares = {"picture": [], "calibrated": [], "cover": []}
        for p, (cover, steps) in zip(pictures, covers):
            data = p["cover"] if label == "Clean" else p["stego"][label]
            picture, calibrated = used_coefficients(data)[0], used_coefficients(calibrate(data))[0]
            distances["picture_to_calibrated"].append(histogram_distance(picture, calibrated, steps))
            distances["picture_to_cover"].append(histogram_distance(picture, cover, steps))
            distances["calibrated_to_cover"].append(histogram_distance(calibrated, cover, steps))
            for name, values in (("picture", picture), ("calibrated", calibrated), ("cover", cover)):
                squares[name].append(float(np.mean((values * steps) ** 2)))
        rows.append({"pictures": "Clean cover" if label == "Clean" else f"Message of {label}",
                     **{f"median_distance_{k}": round(float(np.median(v)), 3) for k, v in distances.items()},
                     **{f"mean_square_{k}": round(float(np.mean(v)), 1) for k, v in squares.items()}})
    return rows


def mode_rows(maps: dict) -> list[dict]:
    """Mean mode-map value of each DCT mode, and how often it is among the 4 highest AC modes."""
    def top4(label):
        order = np.argsort(-maps[label][:, 1:], axis=1)[:, :len(USED_MODES)] + 1
        return np.bincount(order.ravel(), minlength=64)

    tops = {label: top4(label) for label in ("Clean", SIZES[0], SIZES[-1])}
    rows = []
    for mode in range(64):
        rows.append({"mode": mode, "vertical_frequency": mode // 8, "horizontal_frequency": mode % 8,
                     "used_by_team": mode in USED_MODES,
                     "mean_clean": round(float(maps["Clean"][:, mode].mean()), 3),
                     "mean_10_bytes": round(float(maps[SIZES[0]][:, mode].mean()), 3),
                     "mean_full": round(float(maps[SIZES[-1]][:, mode].mean()), 3),
                     "in_top_4_clean": int(tops["Clean"][mode]) if mode else "",
                     "in_top_4_10_bytes": int(tops[SIZES[0]][mode]) if mode else "",
                     "in_top_4_full": int(tops[SIZES[-1]][mode]) if mode else ""})
    return rows


def exactly_found(maps: np.ndarray) -> int:
    """Pictures whose 4 highest AC modes in the mode map are exactly the team's 4 (the DC mode is left out)."""
    top = np.sort(np.argsort(-maps[:, 1:], axis=1)[:, :len(USED_MODES)] + 1, axis=1)
    return int((top == np.sort(USED_MODES)).all(axis=1).sum())


# ============================================================ PNG mode comparison

def png_messages(pictures: list[dict], rng: np.random.Generator) -> list[bytes]:
    """A random message as large as the PNG mode holds, for every tile."""
    return [rng.integers(0, 256, image_stego.capacity(p["png"], "PNG", encrypted=False).max_message_bytes,
                         dtype=np.uint8).tobytes() for p in pictures]


def png_stego(pictures: list[dict], messages: list[bytes], mode: str, rng: np.random.Generator,
              salts: np.random.Generator) -> list[dict | None]:
    """The team's PNG mode (flips, or safe ±1) on every tile: the scores of hardening.py's detectors and
    what changed, or None where embed() refused the picture."""
    import hardening
    import steganalysis

    def values(a):
        return a[:, :, 0] if steganalysis.is_grey(a) else a

    made = []
    for p, message in zip(pictures, messages):
        block = hardening.flips() if mode == PNG_MODES[0] else hardening.plus_minus_one(rng, safe=True)
        try:
            with fixed_salts(salts), block:
                stego = hardening.embed_pixels(p["pixels"], message)
        except image_stego.StegoError:
            made.append(None)
            continue
        made.append({"scores": hardening.scores(stego), "length": len(message), "psnr": psnr(p["pixels"], stego),
                     "changed": int(np.count_nonzero(values(stego) != values(p["pixels"])))})
    return made


def _best_row(hiding_mode, case, clean, stego, groups, detectors, extra) -> dict:
    """The best detector (by AUC) of a hiding mode, with its photo-bootstrap interval and the chance level."""
    import steganalysis

    best = max(detectors, key=lambda d: steganalysis.auc(clean[d], stego[d]))
    interval = photo_bootstrap(clean[best], stego[best], groups)
    chance = chance_of_best(np.array([clean[d] for d in detectors]).T, np.array([stego[d] for d in detectors]).T)
    return {"hiding_mode": hiding_mode, "message": case, **extra, "best_detector": best,
            "auc": round(steganalysis.auc(clean[best], stego[best]), 3),
            "auc_low": round(interval["auc_low"], 3), "auc_high": round(interval["auc_high"], 3),
            "caught_at_5_percent_false_alarms": round(steganalysis.caught_at_5_percent(clean[best], stego[best]), 3),
            "caught_low": round(interval["caught_low"], 3), "caught_high": round(interval["caught_high"], 3),
            "best_of_this_many_by_chance_95": round(chance, 3), "detectors_compared": len(detectors)}


def png_comparison(pictures: list[dict], jpeg_scores: dict, full: list[bytes], rng: np.random.Generator,
                   salts: np.random.Generator) -> tuple[list[dict], dict]:
    """The same messages hidden by the team's PNG mode (flips, and safe ±1 from hardening.py), against the
    seven pixel detectors of hardening.py, next to the JPEG mode against the best of its statistical
    detectors. Also returns every PNG stego picture's scores, for the salt spread."""
    import hardening

    clean_png = [hardening.scores(p["pixels"]) for p in pictures]
    groups = [p["photo"] for p in pictures]
    capacity = round(float(np.mean([p["capacity"] for p in pictures])))
    cases = (("10 bytes", SIZES[0]), (f"{capacity} bytes (full JPEG capacity)", SIZES[-1]),
             ("Full capacity of each mode", None))
    rows, made = [], {}
    for case, jpeg_label in cases:
        label = jpeg_label or SIZES[-1]
        clean, stego = {}, {}
        for d in STATISTICAL:
            clean[d], stego[d] = pair(jpeg_scores, label, d)
        coefficients = [np.count_nonzero(np.abs(used_coefficients(p["stego"][label])[0]
                                                - used_coefficients(p["cover"])[0]) > CHANGED) for p in pictures]
        rows.append(_best_row("JPEG mode (DCT coefficients)", case, clean, stego, groups, STATISTICAL, {
            "mean_message_bytes": round(float(np.mean([len(p["messages"][label]) for p in pictures])), 1),
            "mean_values_changed": round(float(np.mean(coefficients)), 1),
            "mean_psnr_db": round(float(np.mean([psnr(decoded(p["cover"]), decoded(p["stego"][label]))
                                                 for p in pictures])), 1), "refused": 0}))
        for mode in PNG_MODES:
            messages = full if jpeg_label is None else [p["messages"][jpeg_label] for p in pictures]
            result = made[(mode, case)] = png_stego(pictures, messages, mode, rng, salts)
            kept = [i for i, r in enumerate(result) if r is not None]
            clean = {d: [clean_png[i][d] for i in kept] for d in hardening.DETECTORS}
            stego = {d: [result[i]["scores"][d] for i in kept] for d in hardening.DETECTORS}
            rows.append(_best_row(f"{mode} (colour values)", case, clean, stego, [groups[i] for i in kept],
                                  hardening.DETECTORS, {
                "mean_message_bytes": round(float(np.mean([result[i]["length"] for i in kept])), 1),
                "mean_values_changed": round(float(np.mean([result[i]["changed"] for i in kept])), 1),
                "mean_psnr_db": round(float(np.mean([result[i]["psnr"] for i in kept])), 1),
                "refused": len(pictures) - len(kept)}))
    made["clean"] = clean_png
    return rows, made


def salt_spread(pictures: list[dict], jpeg_scores: dict, png_made: dict, full: list[bytes]) -> list[dict]:
    """How much the results move when only the salts (and the ±1 choices) change: the same tiles and the
    same messages, embedded again with each salt seed of SPREAD_SEEDS. Gives this run's value and the lowest
    and highest over all 5 runs, for every detector and for the best one of each hiding mode."""
    import hardening
    import steganalysis

    groups = [p["photo"] for p in pictures]
    clean_png = png_made["clean"]
    cases = ((SIZES[0], "10 bytes"), (SIZES[-1], "Full capacity of each mode"))
    capacity = round(float(np.mean([p["capacity"] for p in pictures])))
    png_case = {SIZES[0]: "10 bytes", SIZES[-1]: "Full capacity of each mode"}
    results: dict[tuple, list] = {}

    def record(setting, message, detectors, clean, stego):
        areas = {d: steganalysis.auc(clean[d], stego[d]) for d in detectors}
        for d in list(detectors) + ["best"]:
            best = max(areas, key=areas.get) if d == "best" else d
            results.setdefault((setting, message, "Best detector" if d == "best" else d), []).append(
                (areas[best], steganalysis.caught_at_5_percent(clean[best], stego[best])))

    def record_png(mode, message, made):
        kept = [i for i, r in enumerate(made) if r is not None]
        record(mode, message, hardening.DETECTORS, {d: [clean_png[i][d] for i in kept] for d in hardening.DETECTORS},
               {d: [made[i]["scores"][d] for i in kept] for d in hardening.DETECTORS})

    runs = [None] + list(SPREAD_SEEDS)
    for seed in runs:
        for label, name in cases:
            message_name = f"{capacity} bytes (full JPEG capacity)" if label == SIZES[-1] else name
            if seed is None:
                scores = jpeg_scores
            else:
                salts = np.random.default_rng(seed)
                with fixed_salts(salts):
                    stego = [image_stego.embed(p["png"], p["messages"][label], output_format="JPEG").image
                             for p in pictures]
                scores = {"Clean": jpeg_scores["Clean"], label: [measure(s)[0] for s in stego]}
                add_fisher(scores, groups, labels=(label,))
            clean, stego = {}, {}
            for d in STATISTICAL:
                clean[d], stego[d] = pair(scores, label, d)
            record("JPEG mode", message_name, STATISTICAL, clean, stego)
            for mode in PNG_MODES:
                if seed is None:
                    made = png_made[(mode, png_case[label])]
                else:
                    messages = full if label == SIZES[-1] else [p["messages"][label] for p in pictures]
                    made = png_stego(pictures, messages, mode, np.random.default_rng(seed + 100),
                                     np.random.default_rng(seed + 200))
                record_png(mode, png_case[label], made)
    rows = []
    for (setting, message, detector), values in results.items():
        areas, caught = np.array(values).T
        rows.append({"hiding_mode": setting, "message": message, "detector": detector, "runs": len(values),
                     "auc_this_run": round(float(areas[0]), 3), "auc_lowest": round(float(areas.min()), 3),
                     "auc_highest": round(float(areas.max()), 3), "caught_this_run": round(float(caught[0]), 3),
                     "caught_lowest": round(float(caught.min()), 3), "caught_highest": round(float(caught.max()), 3)})
    return rows


# ====================================================== robustness against detection

@contextmanager
def step_size(step: int):
    """Inside this block the team's JPEG mode uses this STEP for hiding and reading (48 normally). Member 1's
    file is not modified, and the value is put back when the block ends."""
    saved = image_stego.STEP
    image_stego.STEP = step
    try:
        yield
    finally:
        image_stego.STEP = saved


TRADEOFF_DETECTORS = (BLOCKINESS, MODE_PEAK, HISTOGRAM, FISHER_BLIND, FISHER)


def tradeoff(pictures: list[dict], setting: str, labels, rng: np.random.Generator,
             salts: np.random.Generator) -> list[dict]:
    """For each STEP: does the message survive saving as JPEG again, and how well is it detected? The clean
    pictures are measured again for every STEP, so the payload estimate uses the same step for both."""
    import steganalysis

    groups = [p["photo"] for p in pictures]
    team, rows = image_stego.STEP, []
    for step in STEPS:
        with step_size(step):
            clean = [measure(p["cover"], pixel_detectors=False)[0] for p in pictures]
            for label in labels:
                survived = dict.fromkeys(SURVIVAL_QUALITIES, 0)
                stego_scores, changed = [], []
                for p in pictures:
                    message = rng.integers(0, 256, len(p["messages"][label]), dtype=np.uint8).tobytes()
                    with fixed_salts(salts):
                        stego = image_stego.embed(p["png"], message, output_format="JPEG").image
                    stego_scores.append(measure(stego, pixel_detectors=False)[0])
                    changed.append(np.mean(np.abs(used_coefficients(stego)[0] - used_coefficients(p["cover"])[0])
                                           > CHANGED))
                    for quality in SURVIVAL_QUALITIES:
                        try:
                            survived[quality] += image_stego.extract(resave(stego, quality)) == message
                        except image_stego.StegoError:
                            pass
                scores = {"Clean": clean, label: stego_scores}
                add_fisher(scores, groups, labels=(label,))
                row = {"pictures": setting, "step": step, "team_setting": step == team, "message": label,
                       "message_bytes": round(float(np.mean([len(p["messages"][label]) for p in pictures])), 1),
                       "share_changed": round(float(np.mean(changed)), 3)}
                row.update({f"survives_quality_{q}": round(n / len(pictures), 3) for q, n in survived.items()})
                for detector in TRADEOFF_DETECTORS:
                    row[f"auc_{detector.lower().replace(' ', '_').replace(',', '')}"] = round(
                        steganalysis.auc(*pair(scores, label, detector)), 3)
                rows.append(row)
    return rows


# ======================================================================== charts

AQUA = "#1baf7a"
RAMP = ("#86b6ef", "#3987e5", "#1c5cab", "#0d366b")   # light to dark blue, for the four qualities
CHART_NAMES = {RS: "RS\n(pixels)", SPA: "SPA\n(pixels)", WS: "WS\n(pixels)", BLOCKINESS: "Calibrated\nblockiness",
               MODE_PEAK: "Mode map,\nhighest", MODE_MAP: "Mode map,\ntop 4", HISTOGRAM: "Calibrated\nhistogram",
               PAYLOAD: "Payload\nestimate", FISHER_BLIND: "Fisher,\nblind", FISHER: "Fisher,\n6 features"}


def _style(axes) -> None:
    import charts

    axes.set_facecolor(charts.SURFACE)
    for side in ("top", "right"):
        axes.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        axes.spines[side].set_color(charts.AXIS)
        axes.spines[side].set_linewidth(0.8)
    axes.grid(axis="y", color=charts.GRID, linewidth=0.8)
    axes.set_axisbelow(True)
    axes.tick_params(colors=charts.INK_MUTED, labelsize=9, length=0)


def _bars(axes, x, rows, colour, label, width):
    """Bars of AUC with the photo-bootstrap 95% interval as a thin line, and the value on top."""
    import charts

    values = np.array([r["auc"] for r in rows])
    low, high = np.array([r["auc_low"] for r in rows]), np.array([r["auc_high"] for r in rows])
    bars = axes.bar(x, values, width=width, color=colour, label=label)
    axes.errorbar(x, values, yerr=[values - low, high - values], fmt="none", ecolor=charts.INK_SECONDARY,
                  elinewidth=0.9, capsize=2)
    for bar, value, top in zip(bars, values, high):
        axes.text(bar.get_x() + bar.get_width() / 2, top + 0.015, f"{value:.2f}", ha="center", va="bottom",
                  fontsize=7, color=charts.INK_SECONDARY)


def detection_chart(rows: list[dict], tiles: int, capacity: int):
    import charts

    def file_check(detector):
        values = sorted({r["auc"] for r in rows if r["pictures"] == SETTINGS[0] and r["detector"] == detector})
        return f"{values[0]:.2f}" if len(values) == 1 else f"{values[0]:.2f} to {values[-1]:.2f}"

    figure, axes = charts.new_chart(
        "Calibration catches every JPEG the team makes; the pixel detectors do not",
        f"Detection AUC on {tiles} photo tiles of 256 x 256 (JPEG output, quality {image_stego.JPEG_QUALITY}), "
        "with photo-bootstrap 95% intervals; dashed line = guessing (0.5). Not shown: Huffman tables "
        f"{file_check(HUFFMAN)}, our own format {file_check(FORMAT)}",
        width=12.5, height=4.9)
    x = np.arange(len(STATISTICAL))
    for offset, label, colour, name in ((-0.2, SIZES[0], charts.BLUE, "10-byte message"),
                                        (0.2, SIZES[-1], charts.ORANGE, f"Full ({capacity} bytes)")):
        chosen = [next(r for r in rows if r["pictures"] == SETTINGS[0] and r["message"] == label
                       and r["detector"] == d) for d in STATISTICAL]
        _bars(axes, x + offset, chosen, colour, name, 0.38)
    axes.axhline(0.5, color=charts.INK_MUTED, linewidth=1, linestyle=(0, (4, 3)))
    axes.set_xticks(x, [CHART_NAMES[d] for d in STATISTICAL])
    axes.set_ylim(0, 1.12)
    charts.axis_labels(axes, "", "Detection AUC")
    charts.legend(axes, loc="upper left", ncol=2)
    figure.subplots_adjust(bottom=0.17, left=0.06, right=0.99)
    return charts.save(figure, common.RESULTS / "jpeg_detection.png")


def comparison_chart(rows: list[dict], tiles: int):
    import charts

    figure, axes = charts.new_chart(
        "For the same message, the JPEG mode is far easier to detect than the PNG mode",
        f"Detection AUC of the best detector for each hiding mode, {tiles} photo tiles, with photo-bootstrap 95% "
        "intervals; dashed line = guessing (0.5)", width=9.6, height=4.7)
    cases = list(dict.fromkeys(r["message"] for r in rows))
    modes = list(dict.fromkeys(r["hiding_mode"] for r in rows))
    x = np.arange(len(cases))
    for i, (mode, colour) in enumerate(zip(modes, (charts.BLUE, charts.ORANGE, AQUA))):
        chosen = [next(r for r in rows if r["message"] == c and r["hiding_mode"] == mode) for c in cases]
        _bars(axes, x + (i - 1) * 0.27, chosen, colour,
              mode.replace(" (DCT coefficients)", "").replace(" (colour values)", ""), 0.25)
    png_full = next(r["mean_message_bytes"] for r in rows if r["message"] == cases[-1] and r["hiding_mode"] == modes[1])
    jpeg_full = next(r["mean_message_bytes"] for r in rows if r["message"] == cases[-1] and r["hiding_mode"] == modes[0])
    names = cases[:-1] + [f"{cases[-1]}\n(JPEG {jpeg_full:,.0f} bytes, PNG {png_full:,.0f} on average)"]
    axes.axhline(0.5, color=charts.INK_MUTED, linewidth=1, linestyle=(0, (4, 3)))
    axes.set_xticks(x, names)
    axes.set_ylim(0, 1.3)
    axes.set_yticks(np.arange(0, 1.01, 0.2))
    charts.axis_labels(axes, "", "Detection AUC (best detector)")
    charts.legend(axes, loc="upper left", ncol=3)
    figure.subplots_adjust(bottom=0.17)
    return charts.save(figure, common.RESULTS / "jpeg_vs_png.png")


def histogram_chart(picture: dict):
    import matplotlib.pyplot as plt

    import charts

    figure, panels = plt.subplots(1, 2, figsize=(12, 4.8), dpi=160, sharey=True)
    figure.patch.set_facecolor(charts.SURFACE)
    figure.suptitle("Calibration: a clean JPEG matches its calibrated version, the team's JPEG does not",
                    x=0.015, y=0.98, ha="left", va="top", fontsize=12.5, fontweight="bold", color=charts.INK)
    figure.text(0.015, 0.905, f"Histogram of DCT coefficient (1,2) of the brightness channel over the 8 x 8 blocks of "
                f"one photo tile ({picture['name']}, JPEG quality {image_stego.JPEG_QUALITY}), in the detector's bins "
                f"of {HISTOGRAM_BIN}. Grey dashes: the clean cover", ha="left", va="top", fontsize=9.5,
                color=charts.INK_SECONDARY)
    edges = np.arange(-80 - HISTOGRAM_BIN / 2, 80 + HISTOGRAM_BIN, HISTOGRAM_BIN)
    centres = (edges[:-1] + edges[1:]) / 2

    def histogram(source):
        values, steps = used_coefficients(source)
        counts = np.histogram(values[:, 0] * steps[0], edges)[0]
        return counts / counts.sum()

    for axes, (title, data) in zip(panels, (("Clean JPEG (the cover)", picture["cover"]),
                                            ("Team's JPEG with a 10-byte message", picture["stego"][SIZES[0]]))):
        _style(axes)
        if data is not picture["cover"]:
            axes.step(centres, histogram(picture["cover"]), where="mid", color=charts.INK_MUTED, linewidth=1.3,
                      linestyle=(0, (3, 2)), label="The clean cover")
        for source, colour, label in ((data, charts.BLUE, "The picture"),
                                      (calibrate(data), charts.ORANGE, "Its calibrated version")):
            axes.step(centres, histogram(source), where="mid", color=colour, linewidth=2, label=label)
        axes.set_xlim(-80, 80)
        axes.set_title(title, fontsize=10.5, color=charts.INK, loc="left")
        axes.set_xlabel("Coefficient value (DCT units)", fontsize=9, color=charts.INK_SECONDARY)
        charts.legend(axes, loc="upper right")
    panels[0].set_ylabel("Share of blocks", fontsize=9.5, color=charts.INK_SECONDARY)
    figure.subplots_adjust(top=0.80, left=0.06, right=0.99, bottom=0.13, wspace=0.08)
    return charts.save(figure, common.RESULTS / "jpeg_histogram.png")


def mode_map_chart(maps: dict, found: int, tiles: int):
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.patches import Rectangle

    import charts

    colours = LinearSegmentedColormap.from_list("orange-grey-blue", [charts.ORANGE, "#f0efec", charts.BLUE])
    panels = (("Clean JPEG covers", maps["Clean"].mean(axis=0)), ("With a 10-byte message", maps[SIZES[0]].mean(axis=0)))
    limit = max(np.abs(v[1:]).max() for _, v in panels)
    figure, axes_pair = plt.subplots(1, 2, figsize=(10, 5.6), dpi=160)
    figure.subplots_adjust(top=0.80, left=0.06, right=0.86, bottom=0.10, wspace=0.25)
    figure.patch.set_facecolor(charts.SURFACE)
    figure.suptitle("The blind mode map finds the four coefficients the team's JPEG mode uses",
                    x=0.02, y=0.98, ha="left", va="top", fontsize=12.5, fontweight="bold", color=charts.INK)
    figure.text(0.02, 0.915, f"log((1 + variance in the picture) / (1 + variance after calibration)) for each 8 x 8 "
                f"DCT mode, mean of {tiles} photo tiles; boxes = the team's 4 modes.\nWith a 10-byte message, the 4 "
                f"highest AC modes of a picture are exactly these 4 in {found} of {tiles} pictures", ha="left",
                va="top", fontsize=9, color=charts.INK_SECONDARY)
    for axes, (title, values) in zip(axes_pair, panels):
        grid = values.reshape(8, 8).copy()
        grid[0, 0] = np.nan                                   # the DC mode (average brightness) is not used
        image = axes.imshow(grid, cmap=colours, vmin=-limit, vmax=limit)
        for v in range(8):
            for u in range(8):
                if v or u:
                    axes.text(u, v, f"{grid[v, u]:.1f}".replace("-0.0", "0.0"), ha="center", va="center", fontsize=7.5,
                              color="white" if abs(grid[v, u]) > 0.6 * limit else charts.INK)
        for mode in USED_MODES:
            axes.add_patch(Rectangle((mode % 8 - 0.5, mode // 8 - 0.5), 1, 1, fill=False, edgecolor=charts.INK, linewidth=2))
        axes.set_title(title, fontsize=10.5, color=charts.INK, loc="left")
        axes.set_xticks(range(8))
        axes.set_yticks(range(8))
        axes.tick_params(colors=charts.INK_MUTED, labelsize=8.5, length=0)
        axes.set_xlabel("Horizontal frequency", fontsize=9, color=charts.INK_SECONDARY)
        axes.set_ylabel("Vertical frequency", fontsize=9, color=charts.INK_SECONDARY)
        for side in axes.spines.values():
            side.set_visible(False)
    bar = figure.colorbar(image, cax=figure.add_axes([0.895, 0.16, 0.014, 0.58]))
    bar.ax.tick_params(colors=charts.INK_MUTED, labelsize=8, length=0)
    bar.outline.set_visible(False)
    bar.set_label("Blue: larger in the picture; orange: larger after calibration", fontsize=8.5,
                  color=charts.INK_SECONDARY)
    return charts.save(figure, common.RESULTS / "jpeg_mode_map.png")


def tradeoff_chart(rows: list[dict], tiles: int, large_tiles: int):
    import matplotlib.pyplot as plt

    import charts

    small = [r for r in rows if r["message"] == SIZES[0] and r["pictures"] == SMALL]
    large = [r for r in rows if r["message"] == SIZES[0] and r["pictures"] == LARGE]
    steps = [r["step"] for r in small]
    figure, (left, right) = plt.subplots(1, 2, figsize=(12, 4.8), dpi=160)
    figure.patch.set_facecolor(charts.SURFACE)
    figure.suptitle("Robustness needs bigger changes, and bigger changes are easier to detect",
                    x=0.015, y=0.98, ha="left", va="top", fontsize=12.5, fontweight="bold", color=charts.INK)
    figure.text(0.015, 0.905, f"The team's JPEG mode with other step sizes (the team uses 48), 10-byte message; "
                f"{tiles} tiles of 256 x 256 (solid) and {large_tiles} tiles of 512 x 512 (dashed, detection only)",
                ha="left", va="top", fontsize=9.5, color=charts.INK_SECONDARY)
    for axes in (left, right):
        _style(axes)
        axes.set_xscale("log", base=2)
        axes.set_xticks(steps, [str(s) for s in steps])
        axes.minorticks_off()
        axes.set_xlabel("Step size (STEP)", fontsize=9, color=charts.INK_SECONDARY)
    for quality, colour in zip(SURVIVAL_QUALITIES[1:], RAMP):
        charts.line(left, steps, [r[f"survives_quality_{quality}"] for r in small], colour, f"quality {quality}")
    left.set_ylim(-0.04, 1.08)
    left.set_title("Message still read after saving as JPEG again (256 x 256)", fontsize=10.5, color=charts.INK,
                   loc="left")
    left.set_ylabel("Share of pictures", fontsize=9.5, color=charts.INK_SECONDARY)
    charts.legend(left, loc="lower right")
    for key, colour, label in (("auc_calibrated_histogram", charts.ORANGE, "Calibrated histogram (knows the 4 modes)"),
                               ("auc_calibrated_blockiness", AQUA, "Calibrated blockiness (blind)")):
        charts.line(right, steps, [r[key] for r in small], colour, f"{label}, 256 x 256")
        right.plot(steps, [r[key] for r in large], color=colour, linewidth=1.6, linestyle=(0, (4, 3)), marker="o",
                   markersize=4, markerfacecolor="white", label=f"{label}, 512 x 512")
    right.set_ylim(0.5, 1.02)
    right.set_title("Detection AUC (the bottom of the axis, 0.5, is guessing)", fontsize=10.5, color=charts.INK,
                    loc="left")
    charts.legend(right, loc="lower right")
    figure.subplots_adjust(top=0.78, left=0.06, right=0.99, bottom=0.14, wspace=0.18)
    return charts.save(figure, common.RESULTS / "jpeg_tradeoff.png")


# ========================================================================== main

def main():
    import steganalysis

    if not common.jpeg_ready():
        print("Member 1's JPEG mode does not work on this computer, so it cannot be tested.")
        return
    rng, salts = np.random.default_rng(SEED), np.random.default_rng(SALT_SEED)
    tiles = steganalysis.photo_tiles()
    groups = [steganalysis.photo_of(name) for name in tiles]
    print(f"JPEG steganalysis: {len(tiles)} photo tiles from {len(set(groups))} photos, the team's JPEG output mode.")
    pictures = make_pictures(tiles, rng, salts)
    large = make_pictures(steganalysis.photo_tiles(size=LARGE_TILE), rng, salts)
    large_groups = [p["photo"] for p in large]
    changes = change_rows(pictures, SETTINGS[0]) + change_rows(large, LARGE)
    common.write_table("jpeg_changes", changes)
    common.print_table("What each message changes in the JPEG (means over the tiles)", changes)

    detection, results = [], {}
    for setting, quality in zip(SETTINGS, (None, RESAVE_QUALITY)):
        scores, maps = measure_setting(pictures, quality)
        add_fisher(scores, groups)
        results[setting] = scores, maps
        detection += detection_rows(setting, scores, pictures)
    large_scores, _ = measure_setting(large, None)
    add_fisher(large_scores, large_groups)
    detection += detection_rows(LARGE, large_scores, large)
    common.write_table("jpeg_detection", detection)
    common.print_table("Detection of the team's JPEG mode (AUC and share caught, with photo-bootstrap 95% intervals)",
                       detection, ["pictures", "message", "detector", "auc", "auc_low", "auc_high",
                                   "caught_at_5_percent_false_alarms", "caught_low", "caught_high"])

    scores, maps = results[SETTINGS[0]]
    common.write_table("jpeg_tile_scores", tile_rows(scores, pictures))
    payload = payload_rows(scores, pictures)
    common.write_table("jpeg_payload_estimate", payload)
    common.print_table("Payload estimate against the true share of used coefficients carrying bits", payload)
    calibration = calibration_rows(pictures)
    common.write_table("jpeg_calibration", calibration)
    common.print_table("How well calibration estimates the cover (histogram L1 distances, mean squares)", calibration)

    common.write_table("jpeg_mode_map", mode_rows(maps))
    found = {label: exactly_found(maps[label]) for label in ("Clean",) + SIZES}
    print("\nMode map: the 4 highest AC modes are exactly the team's 4 in "
          + ", ".join(f"{n} of {len(tiles)} ({label})" for label, n in found.items()))
    highest = sorted(zip((s[MODE_MAP] for s in scores["Clean"]), tiles), reverse=True)[:5]
    print("Clean tiles with the highest mode-map (top 4) score: "
          + ", ".join(f"{name} {value:.3f}" for value, name in highest))

    full = png_messages(pictures, rng)
    comparison, png_made = png_comparison(pictures, scores, full, rng, salts)
    common.write_table("jpeg_png_comparison", comparison)
    common.print_table("The same messages in the PNG mode and the JPEG mode", comparison)

    spread = salt_spread(pictures, scores, png_made, full)
    common.write_table("jpeg_salt_spread", spread)
    common.print_table(f"Run-to-run spread over {1 + len(SPREAD_SEEDS)} salt seeds (same tiles, same messages)", spread)

    trade = (tradeoff(pictures, SMALL, (SIZES[0], SIZES[-1]), rng, salts)
             + tradeoff(large, LARGE, (SIZES[0],), rng, salts))
    common.write_table("jpeg_tradeoff", trade)
    common.print_table("Step size: robustness against detectability", trade)

    by_name = {p["name"]: p for p in pictures}
    print("\nCharts:", detection_chart(detection, len(tiles), pictures[0]["capacity"]).name,
          comparison_chart(comparison, len(tiles)).name,
          histogram_chart(by_name.get(HISTOGRAM_TILE, pictures[0])).name,
          mode_map_chart(maps, found[SIZES[0]], len(tiles)).name, tradeoff_chart(trade, len(tiles), len(large)).name)
    print('All tables and charts are in the "results" folder.')


if __name__ == "__main__":
    main()
