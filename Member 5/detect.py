"""Can it be detected? Checks one picture or one text for hidden data, the way an attacker would.

Member 5's steganalysis part. steganalysis.py measures the detectors on many pictures
(the experiment); this module runs all of them on ONE picture or text, for the
"Can it be detected?" panel of the Testing tab. Both use the same detector code below.

Pictures, blind detectors (they know nothing about our app):
  1. Visual attack (Westfeld and Pfitzmann, 1999): the last bit of every value drawn as a picture.
  2. Chi-square attack (Westfeld and Pfitzmann, 1999), scanned from the top-left corner.
  3. RS analysis (Fridrich, Goljan and Du, 2001).
  4. Sample pair analysis, SPA (Dumitrescu, Wu and Wang, 2003).
  5. Weighted stego analysis, WS (Fridrich and Goljan, 2004; improved by Ker and Boehme, 2008).
Pictures, detectors that know something:
  6. Our own format: the public 43-byte header that Member 1's code writes (an attacker with our code).
  7. Known cover: comparison with the public gallery pictures of the website.
  8. Black-and-white picture with colour noise.
  9. Compared with the original, when the attacker has it: a map of every changed value.
 10. Message size: what RS, SPA and WS say the message size is (quantitative steganalysis).
Text:
  1. Invisible characters (zero-width and other format characters).
  2. Our own text format (the DS / DL, TS / TL or ZW packet of Member 2's code).
  3. Spaces and tabs at the ends of lines (the SNOW method).
  4. Look-alike letters from other alphabets (homoglyphs).
  5. Unusual space characters (no-break, thin, em spaces...).
  6. Unicode tag characters and stray variation selectors (invisible "ASCII smuggling").

No detector can prove that something is clean: "nothing found" only means these checks found nothing.

The active warden: a censor who cannot tell which pictures or texts hide something can still
destroy any last-bit message in all of them. wipe_picture() replaces the last bit of every value with a
random bit (invisible: about 51 dB), and wipe_text() removes everything invisible. Both then check what
the team's own readers still find (the team's JPEG mode survives the picture wipe; it is built to).
"""
from __future__ import annotations

import base64
import functools
import io
import math
import re
import unicodedata
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
GALLERY = HERE.parent / "Member 3" / "static" / "gallery"
MAX_PIXELS = 25_000_000                    # the same limit as the Hide page (Member 1)
MAX_PIXELS_FOR_STATISTICS = 1_500_000      # bigger pictures are measured on their centre (speed)


# ===================================================================== chi-square

def _chi2_sf(statistic: float, dof: int) -> float:
    """P(X > statistic) for a chi-square distribution (regularised upper incomplete gamma)."""
    if statistic <= 0 or dof <= 0:
        return 1.0
    a, x = dof / 2.0, statistic / 2.0
    log_front = -x + a * math.log(x) - math.lgamma(a)
    if x < a + 1:                                   # series for the lower part, then 1 - P
        term = total = 1.0 / a
        n = a
        for _ in range(10_000):
            n += 1
            term *= x / n
            total += term
            if abs(term) < abs(total) * 1e-15:
                break
        return max(0.0, 1.0 - total * math.exp(log_front))
    b, c, d = x + 1 - a, 1e300, 1.0 / (x + 1 - a)  # continued fraction for the upper part
    h = d
    for i in range(1, 10_000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1.0 / d
        h *= d * c
        if abs(d * c - 1) < 1e-15:
            break
    return min(1.0, math.exp(log_front) * h)


try:                                    # SciPy gives the same numbers; it is used when installed
    from scipy.stats import chi2 as _scipy_chi2

    def _survival(statistic: float, dof: int) -> float:
        return float(_scipy_chi2.sf(statistic, dof))
except ImportError:                     # the website may run without SciPy
    _survival = _chi2_sf


def chi_square_p(values: np.ndarray) -> float:
    """Westfeld-Pfitzmann chi-square attack. Returns the probability of embedding (near 1 = detected)."""
    histogram = np.bincount(np.asarray(values, dtype=np.int64).ravel(), minlength=256)[:256].astype(np.float64)
    even, odd = histogram[0::2], histogram[1::2]
    expected = (even + odd) / 2
    keep = expected > 4                      # categories with enough data, as in the original attack
    if keep.sum() < 2:
        return 0.0
    statistic = float(np.sum((even[keep] - expected[keep]) ** 2 / expected[keep]))
    return _survival(statistic, int(keep.sum()) - 1)


def chi_square_scan_score(pixels: np.ndarray) -> float:
    """The attack as Westfeld and Pfitzmann use it: test the first 1%, 2%, ... 100% of the picture
    in reading order and keep the highest probability of embedding."""
    values = pixels.reshape(-1)
    return max(chi_square_p(values[: values.size * percent // 100]) for percent in range(1, 101))


def chi_square_curve(pixels: np.ndarray, steps: int = 50) -> list[float]:
    """Probability of embedding over the first 2%, 4%, ... 100% of the picture, read from the top-left."""
    values = pixels.reshape(-1)
    return [round(chi_square_p(values[: max(2, values.size * k // steps)]), 4) for k in range(1, steps + 1)]


# ============================================================================ RS

def _flip_positive(x):  # F1: 0<->1, 2<->3, ... (what LSB replacement does)
    return x ^ 1


def _flip_negative(x):  # F-1: -1<->0, 1<->2, 3<->4, ...
    return ((x + 1) ^ 1) - 1


def _rs_counts(groups: np.ndarray) -> tuple[float, float, float, float]:
    """Share of regular and singular groups for the mask [0, 1, 1, 0] and its negative."""
    mask = np.array([0, 1, 1, 0], dtype=bool)

    def smoothness(g):
        return np.abs(np.diff(g, axis=-1)).sum(axis=-1)

    base = smoothness(groups)
    positive = groups.copy()
    positive[..., mask] = _flip_positive(positive[..., mask])
    negative = groups.copy()
    negative[..., mask] = _flip_negative(negative[..., mask])
    fp, fn = smoothness(positive), smoothness(negative)
    return (float(np.mean(fp > base)), float(np.mean(fp < base)),
            float(np.mean(fn > base)), float(np.mean(fn < base)))


def _rs_channel(channel: np.ndarray) -> float:
    estimates = []
    for plane in (channel, channel.T):                     # horizontal and vertical groups of 4
        height, width = plane.shape
        groups = plane[:, : width // 4 * 4].reshape(height, width // 4, 4).astype(np.int32)
        r_m, s_m, r_n, s_n = _rs_counts(groups)
        r_m1, s_m1, r_n1, s_n1 = _rs_counts(groups ^ 1)   # the same picture with every last bit flipped
        d0, d1 = r_m - s_m, r_m1 - s_m1
        dn0, dn1 = r_n - s_n, r_n1 - s_n1
        a, b, c = 2 * (d1 + d0), dn0 - dn1 - d1 - 3 * d0, d0 - dn0
        if abs(a) < 1e-12:
            x = -c / b if abs(b) > 1e-12 else 0.0
        else:
            disc = b * b - 4 * a * c
            if disc < 0:
                x = -b / (2 * a)
            else:
                roots = ((-b + disc ** 0.5) / (2 * a), (-b - disc ** 0.5) / (2 * a))
                x = min(roots, key=abs)
        estimates.append(x / (x - 0.5) if abs(x - 0.5) > 1e-12 else 1.0)
    return float(np.mean(estimates))


def rs_estimate(pixels: np.ndarray) -> float:
    """RS analysis. Estimated share of colour values carrying a hidden bit (0 = clean)."""
    return float(np.mean([_rs_channel(pixels[:, :, c]) for c in range(pixels.shape[2])]))


# =========================================================================== SPA

def _spa_channel(channel: np.ndarray) -> float:
    estimates = []
    for plane in (channel, channel.T):                     # horizontal and vertical neighbours
        u = plane[:, :-1].astype(np.int32).ravel()
        v = plane[:, 1:].astype(np.int32).ravel()
        v_even = (v & 1) == 0
        x = np.count_nonzero((v_even & (u < v)) | (~v_even & (u > v)))
        y = np.count_nonzero((v_even & (u > v)) | (~v_even & (u < v)))
        z = np.count_nonzero(u == v)
        w = np.count_nonzero(((u >> 1) == (v >> 1)) & (u != v))
        total = u.size
        a, b, c = (w + z) / 2, 2 * x - total, y - x
        if a == 0:
            p = -c / b if b else 0.0
        else:
            disc = b * b - 4 * a * c
            roots = ((-b - max(disc, 0) ** 0.5) / (2 * a), (-b + max(disc, 0) ** 0.5) / (2 * a))
            p = min(roots)
        estimates.append(p)
    return float(np.mean(estimates))


def spa_estimate(pixels: np.ndarray) -> float:
    """Sample pair analysis. Estimated share of colour values carrying a hidden bit (0 = clean)."""
    return float(np.mean([_spa_channel(pixels[:, :, c]) for c in range(pixels.shape[2])]))


# ============================================================================ WS

def _ws_channel(channel: np.ndarray) -> float:
    """Weighted stego analysis on one channel.

    Each value is predicted from its 8 neighbours (Ker and Boehme's filter). LSB replacement
    moves values towards their "flipped" partner, so the sum of (value - flipped value) times
    (value - prediction), weighted towards smooth areas where the prediction is good, is close
    to half the share of values carrying a hidden bit.
    """
    s = channel.astype(np.float64)
    if s.shape[0] < 3 or s.shape[1] < 3:
        return 0.0
    centre = s[1:-1, 1:-1]
    up, down, left, right = s[:-2, 1:-1], s[2:, 1:-1], s[1:-1, :-2], s[1:-1, 2:]
    corners = s[:-2, :-2] + s[:-2, 2:] + s[2:, :-2] + s[2:, 2:]
    prediction = (2 * (up + down + left + right) - corners) / 4
    weight = 1.0 / (5.0 + np.stack([up, down, left, right]).var(axis=0))
    # A value of 0 or 255 cannot be predicted past the end of the range, so it would always lean one
    # way (dark space photos would read as hidden data). Such values get no weight.
    weight = np.where((centre > 0) & (centre < 255), weight, 0.0)
    if weight.sum() == 0:
        return 0.0
    towards_flip = np.where(centre.astype(np.int64) % 2 == 1, 1.0, -1.0)   # value minus its flipped value
    return float(2 * np.sum(weight * towards_flip * (centre - prediction)) / np.sum(weight))


def ws_estimate(pixels: np.ndarray) -> float:
    """Weighted stego (WS) analysis. Estimated share of colour values carrying a hidden bit (0 = clean)."""
    return float(np.mean([_ws_channel(pixels[:, :, c]) for c in range(pixels.shape[2])]))


# ========================================================== ALE (for +-1 changes)

def _ale(counts: np.ndarray) -> float:
    """Amplitude of the local extrema of a histogram: sum of |2 h(n) - h(n-1) - h(n+1)| over the values n
    (1 to 254) where h(n) is a peak or a dip."""
    middle, left, right = counts[1:-1], counts[:-2], counts[2:]
    extreme = (middle - left) * (middle - right) > 0
    return float(np.abs(2 * middle - left - right)[extreme].sum())


def ale_score(pixels: np.ndarray) -> float:
    """ALE detector for +-1 embedding (Zhang, Cox and Doerr, "Steganalysis for LSB matching in images with
    high-frequency noise", IEEE MMSP 2007; the adjacency version follows Cancelli, Doerr, Cox and Barni, ICIP 2008).
    Adding or subtracting 1 at random smooths the histogram of values, so its peaks and dips get smaller.
    Returns minus the ALE of the histogram and of the diagonal of the adjacency histogram (how often two
    neighbours are equal), per value, averaged over the colour channels: higher means smoother, so more
    likely +-1 embedding. The ends 0 and 255 are left out, as in the paper (saturation makes them peaks)."""
    channels = [pixels[:, :, 0]] if pixels.shape[2] == 1 or (
        np.array_equal(pixels[:, :, 0], pixels[:, :, 1]) and np.array_equal(pixels[:, :, 1], pixels[:, :, 2])) \
        else [pixels[:, :, c] for c in range(3)]
    total = 0.0
    for channel in channels:
        values = channel.astype(np.int64)
        histogram = np.bincount(values.reshape(-1), minlength=256).astype(float)
        same = np.concatenate([values[:, :-1][values[:, :-1] == values[:, 1:]], values[:-1, :][values[:-1, :] == values[1:, :]]])
        diagonal = np.bincount(same, minlength=256).astype(float)
        total += (_ale(histogram) + _ale(diagonal)) / channel.size
    return -total / len(channels)


# ================================================================ visual attack

def lsb_plane_png(pixels: np.ndarray, max_side: int = 480) -> str:
    """The visual attack: every value's last bit drawn as black (0) or white (1), as a PNG data URI.
    A clean photo shows shapes from the picture; overwritten last bits look like even noise."""
    from PIL import Image

    plane = ((pixels & 1) * 255).astype(np.uint8)
    if plane.ndim == 3:
        plane = plane[:, :, 0] if plane.shape[2] == 1 else plane[:, :, :3]     # a grey picture has one channel
    picture = Image.fromarray(plane)
    picture.thumbnail((max_side, max_side), Image.NEAREST)   # nearest keeps the bits, no blurring
    buffer = io.BytesIO()
    picture.save(buffer, "PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


# ================================================================ blind heatmap

HEAT_BLOCK = 64          # pixels per block side; smaller blocks give more false hot spots on clean photos


def heat_scores(pixels: np.ndarray) -> np.ndarray:
    """WS on every block of the picture (at most 32 x 32 blocks), limited to 0..1: where is it hidden?"""
    height, width = pixels.shape[:2]
    block = max(32 if min(height, width) < 2 * HEAT_BLOCK else HEAT_BLOCK, math.ceil(max(height, width) / 32))
    rows, columns = max(1, height // block), max(1, width // block)
    scores = np.zeros((rows, columns))
    for i in range(rows):
        for j in range(columns):
            part = pixels[i * block:(i + 1) * block, j * block:(j + 1) * block]
            scores[i, j] = np.mean([_ws_channel(part[:, :, c]) for c in range(part.shape[2])])
    return np.clip(scores, 0.0, 1.0)


def heatmap_png(pixels: np.ndarray, max_side: int = 480) -> tuple[str, float]:
    """The blind heatmap as a picture: the picture dimmed, with red over the blocks that read high
    (from a reading of 0.2 up to fully red at 0.6). Returns the PNG data URI and the share of hot blocks (0.4 or more)."""
    from PIL import Image

    scores = heat_scores(pixels)
    grey = pixels.astype(np.float32).mean(axis=2)
    base = Image.fromarray((40 + 0.45 * grey).astype(np.uint8))
    base.thumbnail((max_side, max_side))
    strength = Image.fromarray((np.clip((scores - 0.2) / 0.4, 0, 1) * 255).astype(np.uint8)).resize(base.size, Image.NEAREST)
    alpha = np.asarray(strength, dtype=np.float32)[:, :, None] / 255 * 0.75
    dim = np.asarray(base, dtype=np.float32)[:, :, None].repeat(3, axis=2)
    picture = (dim * (1 - alpha) + np.array([235, 64, 52], np.float32) * alpha).astype(np.uint8)
    buffer = io.BytesIO()
    Image.fromarray(picture).save(buffer, "PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode(), float(np.mean(scores >= 0.4))


# =============================================================== picture checks

def _level(share: float) -> str:
    """Reading of an estimated hidden share: clean photos read about 0.02 to 0.03 on average."""
    return "strong" if share >= 0.15 else ("weak" if share >= 0.06 else "none")


def _chi_signature(curve: list[float]) -> tuple[str, int]:
    """Plain LSB written from the top-left: high probability at the start that drops where the message ends."""
    if curve[0] < 0.95:
        return ("none" if max(curve) < 0.5 else "weak"), 0
    for k, p in enumerate(curve):
        if p < 0.05:
            return "strong", round(100 * k / len(curve))
    return "weak", 100          # high all the way: plain LSB over the whole picture, or a smooth picture


def _statistics_view(pixels: np.ndarray) -> np.ndarray:
    """At most about 1.5 million pixels, taken from the centre (the detectors work on any region)."""
    height, width = pixels.shape[:2]
    if height * width <= MAX_PIXELS_FOR_STATISTICS:
        return pixels
    side = int(math.sqrt(MAX_PIXELS_FOR_STATISTICS))
    top, left = max(0, (height - side) // 2), max(0, (width - side) // 2)
    return pixels[top:top + side, left:left + side]


def _header_length(data: bytes) -> int | None:
    """The message length in Member 1's header, if the file has a valid one (tag and CRC-32), else None.

    As the reader does, both methods are tried whatever the file type (the JPEG one first for a JPEG), so a
    PNG screenshot of a JPEG-mode picture is still recognised."""
    import image_stego as img
    try:
        picture, file_format, _ = img._load(data)
    except Exception:  # noqa: BLE001 - any failure means no readable header
        return None
    methods = [lambda: img._Jpeg(data), lambda: img._Spatial(picture)]
    if file_format != "JPEG":
        methods.reverse()
    for make in methods:
        try:
            header = make().read(img.HEADER_BYTES, img._HSEED, header=True)
            if header[:4] == img.MAGIC and img._crc(header[:-4]) == header[-4:]:
                return img._HEADER.unpack(header[:-4])[4]
        except Exception:  # noqa: BLE001 - any failure means no readable header
            continue
    return None


def _own_format(data: bytes) -> dict:
    """Does the file carry Member 1's public header? Any attacker with our code can check this."""
    import image_stego as img
    try:
        found = img.extract(data)
    except img.PasswordError:
        length = _header_length(data)
        size = f" of {length:,} bytes" if length is not None else ""
        return {"outcome": "found", "detail": f"Yes: a password-locked Stego Studio message{size}. The header that says "
                "so is public by design, so anyone with the team's code can tell a message is there and how long it is, "
                "but not read it."}
    except img.DependencyError as error:
        return {"outcome": "unavailable", "detail": f"Not checked on this computer: {error}"}
    except img.StegoError:
        length = _header_length(data)
        if length is not None:
            return {"outcome": "found", "detail": f"Yes: a valid Stego Studio header (a message of {length:,} bytes), but "
                    "the message itself is damaged, so it cannot be read. The header alone gives the hiding away."}
        return {"outcome": "none", "detail": "No Stego Studio header: this file was not made by the Hide page "
                "(or it was edited afterwards, which also destroys the message)."}
    kind = _extras_kind(found)
    return {"outcome": "found", "detail": f"Yes: a Stego Studio message with no password ({len(found):,} bytes). "
            f"{kind}Anyone with the team's code can read it."}


def _extras_kind(raw: bytes) -> str:
    try:
        import extras            # Member 3, when the website is running
    except ImportError:
        return ""
    share = extras.parse_share(raw)
    if share:
        return f"It is half {share[1]} of a split message: on its own it is random noise. "
    piece = extras.parse_piece(raw)
    if piece:
        return f"It is piece {piece[1] + 1} of {piece[2]} of a message spread over several pictures. "
    return ""


def _known_cover(pixels: np.ndarray) -> dict:
    """Compare with each public gallery picture of the same size."""
    from PIL import Image

    best = None
    for path in sorted(GALLERY.glob("[0-9][0-9]-*.png")):
        with Image.open(path) as picture:
            if picture.size != (pixels.shape[1], pixels.shape[0]):
                continue
            original = np.asarray(picture.convert("RGB"))
        view = pixels if pixels.ndim == 3 and pixels.shape[2] == 3 else np.repeat(pixels.reshape(*pixels.shape[:2], 1), 3, axis=2)
        difference = np.abs(view.astype(np.int16) - original.astype(np.int16))
        changed, largest = int(np.count_nonzero(difference)), int(difference.max())
        if best is None or changed < best[1]:
            best = (path.stem.split("-", 1)[1].capitalize(), changed, original.size, view, original, largest)
    # The same picture: few values changed, or every value within 1 (hiding, even at full capacity or after a wipe).
    if best is None or (best[1] > 0.05 * best[2] and best[5] > 1):
        return {"outcome": "none", "detail": "Not one of the website's gallery pictures, so there is no public original to compare with."}
    name, changed, total, view, original, _ = best
    if changed == 0:
        return {"outcome": "none", "detail": f"An exact copy of the public gallery picture \"{name}\": nothing was changed.",
                "gallery": name}
    return {"outcome": "found", "detail": f"This is the public gallery picture \"{name}\" with {changed:,} of {total:,} colour "
            "values changed by hiding (red on the map). Anyone can download the original and compare, so a message "
            "hidden in a gallery picture is always detectable this way.", "gallery": name,
            "image": change_map_png(view, original)}


def change_map_png(pixels: np.ndarray, original: np.ndarray, max_side: int = 480) -> str:
    """The known-cover attack as a picture: the original, dimmed, with every changed pixel in red.
    Shrunk to at most max_side pixels by keeping a pixel red if any pixel it stands for changed;
    each mark is drawn 3 x 3 pixels so that a single changed value can be seen."""
    from PIL import Image

    changed = np.any(pixels.astype(np.int16) != original.astype(np.int16), axis=2)
    grey = original.astype(np.float32).mean(axis=2)
    factor = max(1, math.ceil(max(changed.shape) / max_side))
    height, width = math.ceil(changed.shape[0] / factor), math.ceil(changed.shape[1] / factor)
    pad = ((0, height * factor - changed.shape[0]), (0, width * factor - changed.shape[1]))
    red = np.pad(changed, pad).reshape(height, factor, width, factor).any(axis=(1, 3))
    grown = np.pad(red, 1)                         # each mark 3 x 3 pixels, so single changes can be seen
    red = np.logical_or.reduce([grown[i:i + height, j:j + width] for i in range(3) for j in range(3)])
    base = np.pad(grey, pad, mode="edge").reshape(height, factor, width, factor).mean(axis=(1, 3))
    base = (40 + 0.45 * base).astype(np.uint8)
    picture = np.stack([base] * 3, axis=-1)
    picture[red] = (235, 64, 52)
    buffer = io.BytesIO()
    Image.fromarray(picture).save(buffer, "PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def _as_colour(pixels: np.ndarray) -> np.ndarray:
    return pixels if pixels.shape[2] == 3 else np.repeat(pixels, 3, axis=2)


def _is_grey(pixels: np.ndarray) -> bool:
    return pixels.shape[2] == 1 or bool(np.array_equal(pixels[:, :, 0], pixels[:, :, 1])
                                        and np.array_equal(pixels[:, :, 1], pixels[:, :, 2]))


def _compare_with_original(pixels: np.ndarray, original: np.ndarray, file_format: str = "PNG",
                           alpha: np.ndarray | None = None, original_alpha: np.ndarray | None = None) -> dict:
    """The known-cover attack with an original the attacker has (for example the photo on someone's social media)."""
    if pixels.shape[:2] != original.shape[:2]:
        return {"outcome": "unclear", "detail": f"The original is {original.shape[1]} x {original.shape[0]} pixels and this "
                f"picture {pixels.shape[1]} x {pixels.shape[0]}: they cannot be compared value by value."}
    if _is_grey(pixels) and _is_grey(original):             # count grey values once, not three times
        picture, cover = pixels[:, :, :1].astype(np.int16), original[:, :, :1].astype(np.int16)
    else:
        picture, cover = _as_colour(pixels).astype(np.int16), _as_colour(original).astype(np.int16)
    difference = np.abs(picture - cover)
    changed, largest = int(np.count_nonzero(difference)), int(difference.max())
    transparency = ""
    if alpha is not None or original_alpha is not None:
        a = alpha if alpha is not None else np.full(pixels.shape[:2], 255, np.uint8)
        b = original_alpha if original_alpha is not None else np.full(pixels.shape[:2], 255, np.uint8)
        moved = int(np.count_nonzero(a != b))
        transparency = f" The transparency also differs in {moved:,} pixels." if moved else ""
    if changed == 0:
        return {"outcome": "none" if not transparency else "found",
                "detail": "The colour values are identical to the original: nothing was hidden in them." + transparency}
    view = change_map_png(_as_colour(picture.astype(np.uint8)), _as_colour(cover.astype(np.uint8)))
    if file_format in ("JPEG", "MPO"):
        return {"outcome": "unclear", "detail": f"{changed:,} of {picture.size:,} values differ, by up to {largest}. A JPEG "
                "differs from its original anyway, because compression changes values, so this comparison cannot tell. "
                "(The team's JPEG mode changes values by more than 1.)" + transparency, "image": view}
    if largest > 1:
        return {"outcome": "unclear", "detail": f"{changed:,} values differ, by up to {largest}: more than last-bit hiding "
                "changes (exactly 1). The picture was edited or re-compressed, so this comparison alone cannot tell."
                + transparency, "image": view}
    return {"outcome": "found", "detail": f"{changed:,} of {picture.size:,} values differ from the original, each by exactly "
            "1, scattered like hidden bits (red on the map). With the original, last-bit hiding is always visible, with "
            "flips or ±1: keep originals private." + transparency, "image": view}


def _open_picture(data: bytes) -> tuple[np.ndarray, str, np.ndarray | None, bytes | None]:
    """Decode an upload the way the detectors read it, upright like the Hide page shows it (EXIF
    orientation applied): (H x W x 1 grey or H x W x 3 colour values, the file format, the transparency
    channel or None, the colour profile or None)."""
    import warnings

    from PIL import Image, ImageOps, UnidentifiedImageError

    too_large = ("The picture is too large to analyse (at most 25 megapixels and 12,000 pixels on a side, "
                 "like the Hide page).")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as opened:
                if opened.width * opened.height > MAX_PIXELS or max(opened.size) > 12_000:
                    raise OverflowError
                if opened.mode in ("I", "F") or opened.mode.startswith("I;16"):
                    raise ValueError("16-bit and floating-point pictures are not supported: "
                                     "these detectors read 8-bit values.")
                file_format = (opened.format or "?").upper()
                icc = opened.info.get("icc_profile")
                upright = ImageOps.exif_transpose(opened)
                picture = upright.convert("L") if upright.mode in ("L", "1", "LA") else upright.convert("RGB")
                alpha = None
                if "A" in upright.getbands() or "transparency" in upright.info:
                    alpha = np.asarray(upright.convert("RGBA"))[:, :, 3].copy()
    except (OverflowError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ValueError(too_large) from None
    except ValueError as error:
        if "not supported" in str(error):
            raise
        raise ValueError("That file is not a picture these detectors can read.") from None
    except (UnidentifiedImageError, OSError, SyntaxError, EOFError):     # Pillow raises SyntaxError for a broken PNG
        raise ValueError("That file is not a picture these detectors can read.") from None
    pixels = np.asarray(picture)
    if pixels.ndim == 2:
        pixels = pixels[:, :, None]
    if pixels.shape[0] < 16 or pixels.shape[1] < 16:
        raise ValueError("The picture is too small to analyse (at least 16 x 16 pixels).")
    return pixels, file_format, alpha, icc if isinstance(icc, bytes) else None


def _size_estimate(estimates: dict[str, float], values: int, unreliable: bool) -> dict:
    """Quantitative steganalysis: the message size that RS, SPA and WS point to."""
    low, middle, high = sorted(min(max(v, 0.0), 1.0) for v in estimates.values())
    if unreliable or middle < 0.06:
        detail = ("No estimate: " + ("these estimators are not reliable on this picture." if unreliable else
                  f"the readings ({low:.3f} to {high:.3f}) are within what clean photos give."))
        return {"kind": "estimate", "title": "How big is the message? (quantitative steganalysis)", "detail": detail}
    size = middle * values / 8
    return {"kind": "estimate", "title": "How big is the message? (quantitative steganalysis)", "value": f"≈ {size:,.0f} bytes",
            "detail": f"RS, SPA and WS estimate that about {middle:.0%} of the {values:,} colour values carry a hidden bit: "
                      f"a message of about {size:,.0f} bytes if it was written as plain LSB (from {low * values / 8:,.0f} to "
                      f"{high * values / 8:,.0f} bytes by the three estimators). The estimators assume the message is spread "
                      "over the whole picture; one packed into a part of it can read too low. For the team's method the estimate is "
                      "usually well below the true size for large messages (matrix embedding hides more bits per changed "
                      "value), and for small messages the picture's own clean reading dominates, so it can even be too high."}


def check_picture(data: bytes, original: bytes | None = None) -> dict:
    """Run every picture detector. Returns {"steps": [...], "verdict": ...}. With `original` (the picture
    before hiding, if the attacker has it), the two are also compared value by value."""
    pixels, file_format, alpha, _ = _open_picture(data)
    height, width, channels = pixels.shape
    steps = [{"kind": "info", "title": f"{file_format} picture, {width} x {height} pixels",
              "detail": f"{pixels.size:,} colour values ({'grey' if channels == 1 else 'red, green, blue'})."}]

    own = _own_format(data)
    steps.append({"kind": "known", "title": "Our own format: does it carry the Stego Studio header?", **own})
    cover = _known_cover(pixels)
    steps.append({"kind": "known", "title": "Known cover: is it a changed copy of a public gallery picture?", **cover})
    if original:
        try:
            before, _, before_alpha, _ = _open_picture(original)
        except ValueError as error:
            raise ValueError(f"The original: {error}") from None
        steps.append({"kind": "known", "title": "Compared with the original you gave (an attacker who has it)",
                      **_compare_with_original(pixels, before, file_format, alpha, before_alpha)})
    if channels == 3:
        differ = np.count_nonzero((pixels[:, :, 0] != pixels[:, :, 1]) | (pixels[:, :, 1] != pixels[:, :, 2]))
        nearly_grey = differ and int(np.abs(np.diff(pixels.astype(np.int16), axis=2)).max()) <= 2
        steps.append({"kind": "known", "title": "Black-and-white picture with colour noise?",
                      "outcome": "found" if nearly_grey else "none",
                      "detail": (f"Grey everywhere except {differ:,} pixels whose colours differ by 1 or 2: the mark left by "
                                 "hiding in a black-and-white picture saved as colour.") if nearly_grey
                      else "No: the colours look like a normal picture."})

    view = _statistics_view(pixels)
    note = "" if view is pixels else f" (measured on the central {view.shape[1]} x {view.shape[0]} pixels)"
    jpeg = file_format in ("JPEG", "MPO")
    gallery = "gallery" in cover
    small = height * width < 64 * 64
    caveat = (" JPEG files are not suited to these last-bit detectors: compression already scrambles the last bits."
              if jpeg else " The website's gallery pictures are computer-made and read high even when clean."
              if gallery else " This picture is too small for these statistics (under 64 x 64 pixels)." if small else "")
    steps.append({"kind": "visual", "title": "Visual attack: the last bit of every value as a picture",
                  "detail": "Black = last bit 0, white = 1. In a clean photo you can often still see shapes; "
                            "a band of even noise at the top is plain LSB written from the top-left.",
                  "image": lsb_plane_png(pixels), "alt": "The last bit of every value"})
    heat, hot = heatmap_png(pixels)
    steps.append({"kind": "visual", "title": "Where is it hidden? Blind heatmap (WS on every block)", "image": heat,
                  "alt": "Blocks that read high are red",
                  "detail": f"WS measured on every block of the picture, without the original: red blocks read high "
                            f"({hot:.0%} of the blocks here). On clean photos about 3 to 5% of the blocks look hot by chance, mostly in very "
                            "textured areas; plain "
                            "LSB written into part of a picture shows up there as a red region. The team's method leaves no "
                            "clear hot region, because its changes are spread over all the busy tiles." + caveat})
    curve = chi_square_curve(view)
    estimates = {"RS analysis": rs_estimate(view), "Sample pair analysis (SPA)": spa_estimate(view),
                 "Weighted stego analysis (WS)": ws_estimate(view)}
    signature, where = _chi_signature(curve)
    # The drop pattern also appears in some clean photos with a smooth top (5 of the 51 test tiles),
    # so it counts as a strong sign only when one of the three estimators also sees something.
    if signature == "strong" and max(estimates.values()) < 0.06:
        signature = "weak"
    steps.append({"kind": "detector", "title": "Chi-square attack, read from the top-left", "level": signature,
                  "curve": curve,
                  "detail": (f"Probability of hidden data is high at the start and drops after about {where}% of the "
                             "picture: the signature of plain LSB written in reading order." if signature == "strong" and where
                             else f"High at the start, dropping after about {where}% of the picture. Plain LSB written from "
                             "the top-left looks like this, but so do some clean photos with a smooth top, and the other "
                             "detectors see nothing here." if signature == "weak" and where and where < 100
                             else "High everywhere: plain LSB over the whole picture, or a smooth picture (a common false alarm)."
                             if signature == "weak" and curve[0] >= 0.95 else
                             "Some rise, but not the plain-LSB pattern." if signature == "weak" else
                             "No sign of plain LSB in reading order. Changes scattered at random positions, like the "
                             "team's method makes, are invisible to this attack.") + note + caveat})
    for name, share in estimates.items():
        shown = min(max(share, 0.0), 1.0)
        odd = "" if shown == share else (f" (The raw reading, {share:.3f}, is outside 0 to 1: these estimators become "
                                         "unstable when nearly every value carries a hidden bit.)")
        steps.append({"kind": "detector", "title": name, "level": _level(share), "value": round(shown, 3),
                      "detail": f"Estimated share of colour values carrying a hidden bit: {shown:.3f}.{odd} Clean photos read "
                                f"about 0.01 to 0.03 on average, but some textured ones (grass, gravel) up to about 0.3. "
                                f"Plain LSB reads about the share of values it overwrote (0.5 for half of them).{note}{caveat}"})
    steps.append(_size_estimate(estimates, pixels.size, jpeg or gallery or small))

    if any(s.get("outcome") == "found" for s in steps):
        verdict = {"outcome": "found", "title": "Hidden data found",
                   "detail": "At least one check is certain (see the checks marked in red)."}
    else:
        levels = [s["level"] for s in steps if s.get("kind") == "detector"]
        strong, weak = levels.count("strong"), levels.count("weak")
        if (jpeg or gallery or small) and (strong or weak):
            verdict = {"outcome": "possible", "title": "Unclear: these detectors are not reliable on this picture",
                       "detail": "The statistical detectors give signs, but they also do on clean pictures of this kind." + caveat}
        elif strong >= 2:
            verdict = {"outcome": "likely", "title": "Hidden data is likely",
                       "detail": f"{strong} of the 4 statistical detectors give a strong sign of last-bit hiding."}
        elif strong or weak >= 2:
            verdict = {"outcome": "possible", "title": "Possible hidden data",
                       "detail": "Some detectors give a sign, but clean pictures sometimes do too." + caveat}
        else:
            verdict = {"outcome": "none", "title": "Nothing found",
                       "detail": "None of the checks found hidden data. That does not prove the picture is clean: "
                                 "a small message hidden with the team's method is built to pass these detectors."}
    return {"steps": steps, "verdict": verdict}


# ================================================================== text checks

ODD_SPACES = {" ": "no-break space", " ": "Ogham space", "᠎": "Mongolian vowel separator",
              **{chr(c): unicodedata.name(chr(c)).lower() for c in range(0x2000, 0x200b)},
              " ": "narrow no-break space", " ": "medium mathematical space", "　": "ideographic space"}
# Letters from other alphabets that look like Latin letters.
HOMOGLYPHS = set("АВЕЅІЈКМНОРСТХУаеіјорсхуѕԁһԛԝӏΑΒΕΖΗΙΚΜΝΟΡΤΥΧαοιν")
EMOJI_BEFORE_SELECTOR = re.compile(r"[©®‼⁉™ℹ〰〽㊗㊙←-⯿☀-➿\U0001f000-\U0001faff#*0-9]")
# England, Scotland and Wales flags: a black flag, tag letters, then the cancel tag (standard emoji).
FLAG_TAGS = re.compile("\U0001F3F4\U000E0067\U000E0062(?:\U000E0065\U000E006E\U000E0067|\U000E0073\U000E0063\U000E0074"
                       "|\U000E0077\U000E006C\U000E0073)\U000E007F")     # only the three real flags: gbeng, gbsct, gbwls
# Invisible characters outside the "format" category: combining grapheme joiner, Hangul fillers,
# Mongolian free variation selectors.
EXTRA_INVISIBLE = {"\u034f", "\u115f", "\u1160", "\u3164", "\uffa0", "\u180b", "\u180c", "\u180d", "\u180f"}
# Format characters that are drawn on screen (Arabic number signs, end of ayah, Syriac and Kaithi marks).
VISIBLE_FORMAT = {chr(c) for c in (0x0600, 0x0601, 0x0602, 0x0603, 0x0604, 0x0605, 0x06DD, 0x070F, 0x0890, 0x0891,
                                   0x08E2, 0x110BD, 0x110CD)}
# Scripts that join or split letters with U+200C / U+200D as part of normal spelling.
NO_SPACE_SCRIPTS = {"THAI", "KHMER", "LAO", "MYANMAR"}      # write words without spaces; U+200B marks word breaks
JOINING_SCRIPTS = {"ARABIC", "SYRIAC", "DEVANAGARI", "BENGALI", "GURMUKHI", "GUJARATI", "ORIYA", "TAMIL", "TELUGU",
                   "KANNADA", "MALAYALAM", "SINHALA", "MYANMAR", "KHMER", "MONGOLIAN", "NKO"}
# French typography puts a no-break space before ! ? ; : and inside « », and between thousands.
FRENCH_SPACE = re.compile(r"[\u00a0\u202f](?=[!?;:»%€])|(?<=«)[\u00a0\u202f]|(?<=\d)[\u00a0\u202f](?=\d{3})")


def _invisible(text: str) -> list[tuple[int, str]]:
    """Every character that takes no space on screen: format characters (zero-width and others, but not the
    few that are drawn) and the other invisible characters in EXTRA_INVISIBLE. Tag characters are checked apart."""
    return [(i, ch) for i, ch in enumerate(text)
            if ((unicodedata.category(ch) == "Cf" and ch not in VISIBLE_FORMAT) or ch in EXTRA_INVISIBLE)
            and not 0xE0000 <= ord(ch) <= 0xE007F]


def _is_emoji(ch: str) -> bool:
    """Emoji and the symbols that emoji sequences use (arrows, black squares, ©, ™...)."""
    return ord(ch) >= 0x1F000 or 0x2190 <= ord(ch) <= 0x2BFF or ch in "©®‼⁉™ℹ〰〽㊗㊙"


def _is_cjk(ch: str) -> bool:
    code = ord(ch)
    return 0x3400 <= code <= 0x4DBF or 0x4E00 <= code <= 0x9FFF or 0xF900 <= code <= 0xFAFF or 0x20000 <= code <= 0x3FFFF


def _script(ch: str) -> str:
    return unicodedata.name(ch, "").split(" ")[0]


@functools.lru_cache(maxsize=8)      # asked once per direction mark: scan each text only once
def _has_right_to_left(text: str) -> bool:
    return any(unicodedata.bidirectional(ch) in ("R", "AL") for ch in text)


def _selector_explained(text: str, i: int) -> bool:
    """A variation selector right after an emoji or symbol (text or emoji style) or after a CJK ideograph
    (Japanese and Chinese glyph variants) is normal."""
    return bool(i) and (EMOJI_BEFORE_SELECTOR.match(text[i - 1]) is not None or _is_cjk(text[i - 1]))


def _is_arabic_letter(ch: str) -> bool:
    return unicodedata.category(ch).startswith("L") and unicodedata.name(ch, "").startswith("ARABIC")


def _explained(text: str, i: int) -> bool:
    """A single invisible character that normal writing needs: U+200D gluing emoji into one (a family),
    U+200C / U+200D inside Persian, Arabic or Indic words, a zero-width space between words of Thai, Khmer,
    Lao or Myanmar (which have no spaces), a byte-order mark at the start, a soft hyphen inside a word, and
    direction marks in a text that contains right-to-left letters."""
    before, after = (text[i - 1] if i else ""), (text[i + 1] if i + 1 < len(text) else "")
    if text[i] == "\ufeff":
        return i == 0
    if text[i] == "\u00ad":
        return bool(before and after) and before.isalpha() and after.isalpha()
    if text[i] == "\u200b":
        return bool(before and after) and _script(before) in NO_SPACE_SCRIPTS and _script(after) in NO_SPACE_SCRIPTS
    if text[i] in ("\u200e", "\u200f", "\u061c"):
        return _has_right_to_left(text)
    if text[i] not in ("\u200c", "\u200d") or not (before and after):
        return False
    if text[i] == "\u200d":
        j = i - 1
        while j > 0 and text[j] in ("\ufe0f", "\ufe0e"):   # rainbow flag, heart on fire: emoji, selector, joiner
            j -= 1
        if _is_emoji(text[j]) and _is_emoji(after):
            return True
    if unicodedata.combining(before) == 9:                 # after a virama: Indic conjuncts, the Sinhala "Sri"
        return True
    script = _script(before)                              # Persian, Arabic, Indic spelling inside one word
    return (script in JOINING_SCRIPTS and script == _script(after)
            and unicodedata.category(before)[0] in "LM" and unicodedata.category(after)[0] == "L")


TEXT_TAGS = (b"TS", b"TL", b"DS", b"DL")     # Member 2's packets: one block (TS, TL) or spread over spaces (DS, DL)


def _read_team_packet(txt, text: str) -> tuple[str, str, bytes]:
    """Member 2's reader, but only a packet with a known tag counts: any 8 or more of its invisible
    characters decode to some bytes, for example zero-width characters left by another method."""
    mode, run, packet = txt.read_packet(text)
    if packet[:2] not in ((b"ZW",) if mode == "Legacy" else TEXT_TAGS):
        raise ValueError("the invisible characters do not start with a known tag: TS, TL, DS, DL or ZW")
    return mode, run, packet


def _longest_run(positions: list[int], text: str) -> int:
    """Longest run of invisible characters, allowing spaces and line breaks inside (apps wrap long text)."""
    best = run = 0
    previous = None
    for i in positions:
        if previous is not None and text[previous + 1:i].strip() == "":
            run += 1
        else:
            run = 1
        best, previous = max(best, run), i
    return best


def check_text(text: str) -> dict:
    """Run every text detector. Returns {"steps": [...], "verdict": ...}."""
    if not text:
        raise ValueError("Paste a text first.")
    steps = [{"kind": "info", "title": f"{len(text):,} characters, {len(text.encode('utf-8')):,} bytes",
              "detail": f"{len(text.splitlines()) or 1} line(s)."}]

    hidden = _invisible(text)
    run = _longest_run([i for i, _ in hidden], text)
    unexplained = [(i, ch) for i, ch in hidden if not _explained(text, i)]
    names = sorted({f"U+{ord(ch):04X} {unicodedata.name(ch, '?').lower()}" for _, ch in hidden})
    normal = len(hidden) - len(unexplained)
    steps.append({"kind": "detector", "title": "Invisible characters",
                  "level": "strong" if run >= 8 or len(unexplained) >= 16 else ("weak" if unexplained else "none"),
                  "detail": (f"{len(hidden):,} invisible characters, the longest run {run:,} in a row: "
                             + ", ".join(names[:6]) + ". A run of 8 or more, or many spread between the words, "
                             "is what zero-width steganography leaves."
                             + (f" {normal} of them are normal: they join emoji or Persian letters." if normal else ""))
                  if hidden else "None. Zero-width steganography (like the team's) always adds dozens of them."})

    try:
        import text_stega as txt     # Member 2
        mode, run_chars, packet = _read_team_packet(txt, text)
        tag = packet[:2]
        if mode == "Legacy":
            what = "the website's first text format (tag ZW)"
        elif tag in (b"TL", b"DL"):
            what = f"a password-locked message (tag {tag.decode('ascii')})"
        else:
            what = f"a message with no password (tag {tag.decode('ascii')}), {int.from_bytes(packet[2:4], 'big'):,} bytes"
        own = {"outcome": "found", "detail": f"Yes: {len(run_chars):,} hidden characters in {mode} mode hold {what}. "
               "The packet format is public, so anyone with the team's code can tell a message is there."}
    except ImportError:
        own = {"outcome": "unavailable", "detail": "Member 2's code is not available here."}
    except ValueError as error:
        own = {"outcome": "none", "detail": f"No Stego Studio packet ({error})"}
    steps.append({"kind": "known", "title": "Our own format: a Stego Studio text packet?", **own})

    lines = text.rstrip("\r\n").splitlines()          # any line break (a web form sends CRLF)
    trailing = [line[len(line.rstrip(" \t")):] for line in lines if line != line.rstrip(" \t")]
    end = lines[-1][len(lines[-1].rstrip(" \t")):] if lines else ""
    if end and len(end) < 2 and "\t" not in end:          # one space at the very end of a text is normal typing
        trailing.remove(end)
    tabs = sum(t.count("\t") for t in trailing)
    steps.append({"kind": "detector", "title": "Spaces and tabs at the ends of lines (SNOW method)",
                  "level": "strong" if len(trailing) >= 3 and (tabs or sum(map(len, trailing)) >= 8)
                  else ("weak" if tabs or sum(map(len, trailing)) >= 2 else "none"),
                  "detail": (f"{len(trailing)} line(s) end with {sum(map(len, trailing))} invisible spaces or tabs "
                             f"({tabs} tabs). SNOW hides bits in exactly these places.") if trailing
                  else "No line ends with spaces or tabs."})

    words = re.findall(r"\w+", text)
    mixed = sorted({w for w in words if any(ch in HOMOGLYPHS for ch in w) and re.search(r"[A-Za-z]", w)})
    steps.append({"kind": "detector", "title": "Look-alike letters from other alphabets",
                  "level": "strong" if len(mixed) >= 2 else ("weak" if mixed else "none"),
                  "detail": (f"{len(mixed)} word(s) mix Latin letters with Cyrillic or Greek look-alikes, for example "
                             + ", ".join(f"\"{w}\"" for w in mixed[:4]) + ". Swapping letters for look-alikes can hide bits.")
                  if mixed else "None: no word mixes Latin letters with look-alikes from other alphabets."})

    odd = [ch for ch in FRENCH_SPACE.sub(" ", text) if ch in ODD_SPACES]
    steps.append({"kind": "detector", "title": "Unusual space characters",
                  "level": "strong" if len(odd) >= 8 else ("weak" if odd else "none"),
                  "detail": (f"{len(odd)} unusual spaces: " + ", ".join(sorted({ODD_SPACES[c] for c in odd})[:5])
                             + ". Choosing between space characters is another way to hide bits.") if odd
                  else "None: only normal spaces."})

    tags = [ch for ch in FLAG_TAGS.sub("", text) if 0xE0000 <= ord(ch) <= 0xE007F]
    selectors = [i for i, ch in enumerate(text)
                 if (0xFE00 <= ord(ch) <= 0xFE0F or 0xE0100 <= ord(ch) <= 0xE01EF) and not _selector_explained(text, i)]
    smuggled = "".join(chr(ord(c) - 0xE0000) for c in tags if 0x20 <= ord(c) - 0xE0000 < 0x7F)
    steps.append({"kind": "detector", "title": "Unicode tag characters and stray variation selectors",
                  "level": "strong" if tags or len(selectors) >= 4 else ("weak" if selectors else "none"),
                  "detail": (f"{len(tags)} invisible tag characters" + (f" spelling \"{smuggled[:60]}\"" if smuggled else "")
                             + f" and {len(selectors)} variation selectors not after an emoji. Both are invisible and "
                             "are used to smuggle text.") if tags or selectors
                  else "None."})

    if any(s.get("outcome") == "found" for s in steps):
        verdict = {"outcome": "found", "title": "Hidden data found", "detail": "Our own format was recognised."}
    else:
        levels = [s["level"] for s in steps if s.get("kind") == "detector"]
        if "strong" in levels:
            verdict = {"outcome": "likely", "title": "Hidden data is likely",
                       "detail": "A text-steganography trick was found (see the checks marked in red)."}
        elif "weak" in levels:
            verdict = {"outcome": "possible", "title": "Possible hidden data",
                       "detail": "Something unusual was found, but ordinary texts sometimes contain it too."}
        else:
            verdict = {"outcome": "none", "title": "Nothing found",
                       "detail": "None of the checks found hidden data. Methods that change the words themselves "
                                 "(synonyms, text written by a language model) cannot be found by these checks."}
    return {"steps": steps, "verdict": verdict}


# ============================================================ the active warden

def _psnr(a: np.ndarray, b: np.ndarray) -> float:
    mse = float(np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2))
    return float("inf") if mse == 0 else 10 * math.log10(255 ** 2 / mse)


def _team_reads_picture(data: bytes) -> str:
    """What Member 1's reader finds: 'message', 'locked message' or 'nothing'."""
    try:
        import image_stego as img
    except ImportError:
        return "unavailable"
    try:
        img.extract(data)
        return "message"
    except img.PasswordError:
        return "locked message"
    except img.DependencyError:
        return "unavailable"
    except img.StegoError:
        return "nothing"


def wipe_picture(data: bytes, seed: int | None = None) -> dict:
    """What a censor does with pictures it cannot judge: replace the last bit of every value with a random
    bit. Any last-bit message is destroyed (flips or +-1, any password), and nobody can see the change.
    (Flipping every last bit would NOT do: in the team's groups of 7, 1 XOR 2 XOR ... XOR 7 = 0, so
    the hidden bits would survive.) Returns {"image": PNG data URI, "steps": [...]}."""
    from PIL import Image

    pixels, file_format, alpha, icc = _open_picture(data)
    rng = np.random.default_rng(seed)
    grey = _is_grey(pixels)                          # a black-and-white picture stays grey (no colour noise added)
    pixels = pixels[:, :, :1] if grey else pixels
    wiped = (pixels & 0xFE) | rng.integers(0, 2, pixels.shape, dtype=np.uint8)
    if grey:
        picture = Image.fromarray(wiped[:, :, 0])
        if alpha is not None:
            picture = Image.merge("LA", (picture, Image.fromarray(alpha)))
    else:
        picture = Image.fromarray(wiped)
        if alpha is not None:
            picture.putalpha(Image.fromarray(alpha))
    buffer = io.BytesIO()
    picture.save(buffer, "PNG", **({"icc_profile": icc} if icc and not grey else {}))   # same colours as before
    png = buffer.getvalue()
    changed = int(np.count_nonzero(wiped != pixels))
    hidden = ("message", "locked message")
    before, after = _team_reads_picture(data), _team_reads_picture(png)
    if file_format in ("JPEG", "MPO"):
        # The team's JPEG mode hides in DCT coefficients, built to survive re-compression: save the wiped
        # picture as JPEG again (as the Hide page does) and look once more.
        again = io.BytesIO()
        picture.convert("RGB").save(again, "JPEG", quality=95, subsampling=0)
        after = max(after, _team_reads_picture(again.getvalue()), key=lambda result: result in hidden)
    survived = after in hidden
    detail = f"Before: {before}. After: {after}."
    if before in hidden and survived:
        detail += (" The message survived: the team's JPEG mode hides in the JPEG's DCT coefficients, not in last bits, "
                   "and it is built to survive re-compression. This wipe removes last-bit messages only.")
    elif before in hidden:
        detail += " The message is gone: its header and every hidden bit are now random."
    steps = [
        {"kind": "info", "title": "Every last bit replaced by a random bit",
         "detail": f"{changed:,} of {pixels.size:,} colour values changed, each by 1 (PSNR {_psnr(pixels, wiped):.1f} dB: "
                   "nobody can see it). Saved as PNG."},
        {"kind": "known", "title": "The team's reader, before and after",
         "outcome": "found" if survived else "gone" if before in hidden else "unavailable" if before == "unavailable"
         else "none", "detail": detail},
        {"kind": "info", "title": "The price",
         "detail": "A wiped picture reads as full of hidden data to SPA and WS (every last bit is now random; RS becomes "
                   "unstable), so a censor would rather wipe every picture than accuse anyone. Last-bit hiding (PNG and BMP) "
                   "cannot survive this; methods built for robustness, like the team's JPEG mode, can, at the cost of "
                   "capacity and detectability."},
    ]
    return {"image": "data:image/png;base64," + base64.b64encode(png).decode(), "steps": steps}


# Look-alike letters and the Latin letters they imitate.
LATIN_FOR = dict(zip("АВЕЅІЈКМНОРСТХУаеіјорсхуѕԁһԛԝӏΑΒΕΖΗΙΚΜΝΟΡΤΥΧαοιν",
                     "ABESIJKMHOPCTXYaeijopcxysdhqwlABEZHIKMNOPTYXaoiv"))


def wipe_text(text: str) -> dict:
    """What a censor does with texts: remove the invisible characters, the spaces and tabs at line ends and
    the stray tag characters and variation selectors, turn unusual spaces into normal ones and look-alike
    letters inside Latin words into Latin ones. Normal emoji, flags, Persian, Arabic and Indic spelling and
    CJK glyph variants are kept. Returns {"text": cleaned text, "steps": [...]}."""
    if not text:
        raise ValueError("Paste a text first.")
    removed = {"invisible": 0, "tags": 0, "selectors": 0, "trailing": 0, "spaces": 0, "letters": 0}
    in_flag = set()
    for match in FLAG_TAGS.finditer(text):
        in_flag.update(range(match.start(), match.end()))
    invisible = {i for i, _ in _invisible(text) if not _explained(text, i)}
    out = []
    for i, ch in enumerate(text):
        code = ord(ch)
        if 0xE0000 <= code <= 0xE007F and i not in in_flag:
            removed["tags"] += 1
        elif (0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF) and not _selector_explained(text, i):
            removed["selectors"] += 1
        elif i in invisible:
            removed["invisible"] += 1
        else:
            out.append(ch)
    cleaned = "".join(out)

    def strip_end(match: re.Match) -> str:                  # spaces at the end of a line, any kind of line break
        removed["trailing"] += len(match.group(1))
        return ""

    one = "[ \\t" + "".join(ODD_SPACES) + "]"
    # A run of blanks is tried only from its start (the look-behind), so a long run costs linear time.
    cleaned = re.sub(f"(?<!{one})({one}+)(?=\\r\\n|[\\n\\r\\x0b\\x0c\\x1c-\\x1e\\x85\\u2028\\u2029]|$)", strip_end, cleaned)
    french = {m.start() for m in FRENCH_SPACE.finditer(cleaned)}
    spaced = []
    for i, ch in enumerate(cleaned):
        if ch in ODD_SPACES and i not in french:
            removed["spaces"] += 1
            spaced.append(" ")
        else:
            spaced.append(ch)
    cleaned = "".join(spaced)

    def latin(word: re.Match) -> str:
        w = word.group(0)
        if not (re.search(r"[A-Za-z]", w) and any(c in LATIN_FOR for c in w)):
            return w
        removed["letters"] += sum(c in LATIN_FOR for c in w)
        return "".join(LATIN_FOR.get(c, c) for c in w)

    cleaned = re.sub(r"\w+", latin, cleaned)

    def team_reads(t: str) -> str:
        try:
            import text_stega as txt
        except ImportError:
            return "unavailable"
        try:
            _read_team_packet(txt, t)
            return "message"
        except ValueError:
            return "nothing"

    before, after = team_reads(text), team_reads(cleaned)
    parts = [f"{removed['invisible']} invisible characters", f"{removed['tags']} tag characters",
             f"{removed['selectors']} stray variation selectors", f"{removed['trailing']} spaces or tabs at line ends",
             f"{removed['spaces']} unusual spaces made normal", f"{removed['letters']} look-alike letters made Latin"]
    steps = [
        {"kind": "info", "title": "Everything invisible removed",
         "detail": "Removed or replaced: " + ", ".join(parts) + ". The text reads the same; normal emoji, flags, "
                   "Persian, Arabic and Indic spelling are kept. Not caught: words written entirely in look-alike letters."},
        {"kind": "known", "title": "The team's reader, before and after",
         "outcome": "found" if after == "message" else "gone" if before == "message" else "none",
         "detail": f"Before: {before}. After: {after}." + (" The message is gone." if before == "message" and after == "nothing" else "")},
        {"kind": "info", "title": "The price",
         "detail": "Many chat apps and e-mail systems already do part of this. Text hiding that changes the words "
                   "themselves (synonyms) would survive, but it holds far less."},
    ]
    return {"text": cleaned, "steps": steps}
