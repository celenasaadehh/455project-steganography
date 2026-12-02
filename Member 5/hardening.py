"""Hardening experiment: can the team's picture method be made harder to detect?

The detection experiment (steganalysis.py) showed that the four classic detectors (chi-square,
RS, SPA and WS) catch some of the team's pictures when the message is nearly as large as the
picture allows. All four look for the same weakness: changing a value by FLIPPING its last bit
only ever swaps 2k and 2k+1 (for example 100 <-> 101, never 101 <-> 102), which leaves a
pattern in the statistics.

The fix from the research is "LSB matching" (also called +-1 embedding): when a last bit has to
change, add or subtract 1 at random instead of flipping it. The last bit ends up the same, so the
message is the same and the picture changes by the same amount, but the 2k <-> 2k+1 pattern
disappears. This script tries that on the team's real code (Member 1's image_stego.py),
without changing Member 1's file:

  Team's method (flips)   embed() exactly as it is.
  Simple +-1              Member 1's own write step, then every flip turned into +1 or -1.
  Safe +-1                The same, but in the few 8 x 8 tiles where a +-1 change would make the
                          reader pick different tiles, the change stays a flip (a flip never
                          changes the top 7 bits, which is all the tile choice looks at).

It measures:
  1. Does it still work? embed() checks every picture it makes; how often does it refuse?
  2. Is it harder to detect? AUC of seven detectors: the four classic ones from detect.py and three
     made for +-1 embedding, so the test is fair:
       HCF-COM            Harmsen and Pearlman (2003), calibrated by Ker (2005). +-1 changes
                          blur the histogram of values; this measures the blur (the "centre of
                          mass" of the histogram's Fourier transform) and compares it with a
                          half-size copy of the picture, which the hidden data barely affects.
       Adjacency HCF-COM  Ker (2005). The same idea on pairs of neighbouring values, which are
                          normally very similar, so the blur shows more clearly.
       ALE                Zhang, Cox and Doerr (2007), adjacency version after Cancelli et al. (2008):
                          the peaks and dips of the histogram get smaller under +-1 changes.

Pictures: the same 51 photo tiles (256 x 256) as the detection experiment.

Run from the "Member 5" folder:
    python hardening.py
Tables and a chart are saved in the "results" folder.
"""
from __future__ import annotations

from contextlib import contextmanager

import threading

import numpy as np

import common
from common import image_stego, to_bytes, to_image
from detect import ale_score, chi_square_scan_score, rs_estimate, spa_estimate, ws_estimate

RATES = (0.05, 0.10, 0.20)     # hidden bits per colour value; the team's method holds up to ~0.21
FLIPS = "Team's method (flips)"
SIMPLE = "Simple ±1"
SAFE = "Safe ±1"
DETECTORS = ("Chi-square", "RS analysis", "SPA", "WS", "HCF-COM", "Adjacency HCF-COM", "ALE")


# ============================================================ detectors made for ±1

def _downsample(channel: np.ndarray) -> np.ndarray:
    """Ker's calibration picture: the average of every 2 x 2 block (rounded down)."""
    h, w = channel.shape[0] // 2 * 2, channel.shape[1] // 2 * 2
    c = channel[:h, :w].astype(np.uint16)
    return ((c[0::2, 0::2] + c[1::2, 0::2] + c[0::2, 1::2] + c[1::2, 1::2]) // 4).astype(np.uint8)


def _centre_of_mass(histogram: np.ndarray) -> float:
    """Centre of mass of the histogram's Fourier transform (frequencies 0 to N/2 in each direction).
    Blurring the histogram removes high frequencies, so the centre of mass moves down."""
    size = histogram.shape[0] // 2 + 1
    magnitude = np.abs(np.fft.fftn(histogram))[(slice(0, size),) * histogram.ndim]
    frequency = sum(np.indices(magnitude.shape))
    return float((frequency * magnitude).sum() / magnitude.sum())


def _histogram(channel: np.ndarray) -> np.ndarray:
    return np.bincount(channel.reshape(-1), minlength=256).astype(float)


def _adjacency_histogram(channel: np.ndarray) -> np.ndarray:
    """How often each pair of values (a, b) sits side by side, across and down."""
    pairs = np.concatenate([channel[:, :-1].reshape(-1).astype(np.int64) * 256 + channel[:, 1:].reshape(-1),
                            channel[:-1, :].reshape(-1).astype(np.int64) * 256 + channel[1:, :].reshape(-1)])
    return np.bincount(pairs, minlength=65536).reshape(256, 256).astype(float)


def _channels(pixels: np.ndarray) -> list[np.ndarray]:
    if pixels.ndim == 2:
        return [pixels]
    if np.array_equal(pixels[:, :, 0], pixels[:, :, 1]) and np.array_equal(pixels[:, :, 1], pixels[:, :, 2]):
        return [pixels[:, :, 0]]                       # a black-and-white picture: one value per pixel
    return [pixels[:, :, i] for i in range(3)]


def hcf_com_score(pixels: np.ndarray, histogram=_histogram) -> float:
    """Calibrated HCF-COM: 1 - COM(picture) / COM(half-size picture), averaged over the colour
    channels. Higher means a more blurred histogram, so more likely ±1 embedding."""
    return float(np.mean([1 - _centre_of_mass(histogram(c)) / _centre_of_mass(histogram(_downsample(c)))
                          for c in _channels(pixels)]))


def adjacency_hcf_score(pixels: np.ndarray) -> float:
    return hcf_com_score(pixels, _adjacency_histogram)


def scores(pixels: np.ndarray) -> dict[str, float]:
    return {"Chi-square": chi_square_scan_score(pixels), "RS analysis": rs_estimate(pixels),
            "SPA": spa_estimate(pixels), "WS": ws_estimate(pixels),
            "HCF-COM": hcf_com_score(pixels), "Adjacency HCF-COM": adjacency_hcf_score(pixels), "ALE": ale_score(pixels)}


# ========================================================= ±1 on the team's real code

def _reader_values(codec) -> np.ndarray:
    """The values Member 1's reader would use in the picture as it is now (its own tile choice)."""
    a = codec.rgb.reshape(codec.shape) if codec.grey else codec.rgb.reshape(*codec.shape, 3)
    if codec.grey:
        a = np.stack([a] * 3, axis=2)
    if codec.alpha is not None:
        a = np.dstack([a, codec.alpha])
    return image_stego._Spatial(common.Image.fromarray(a)).indices


_WRITE = image_stego._Spatial.write
_RENDER = image_stego._Spatial.render


@contextmanager
def _patched(write, render):
    """Swap Member 1's write and render steps for the block, and put them back afterwards. If Member 1's
    code has its own tile-keeping step (the safe ±1 change suggested to Member 1), it is switched off,
    so each variant below does exactly what it says whichever version of image_stego.py is installed."""
    keep_tiles = image_stego._Spatial.__dict__.get("_keep_tiles")
    owner = threading.get_ident()          # another thread (a real Hide on the website) keeps Member 1's own steps

    def own_write(self, *args, **kwargs):
        return (write if threading.get_ident() == owner else _WRITE)(self, *args, **kwargs)

    def own_render(self, *args, **kwargs):
        return (render if threading.get_ident() == owner else _RENDER)(self, *args, **kwargs)

    image_stego._Spatial.write, image_stego._Spatial.render = own_write, own_render
    if keep_tiles is not None:
        image_stego._Spatial._keep_tiles = lambda self: None if threading.get_ident() == owner else keep_tiles(self)
    try:
        yield
    finally:
        image_stego._Spatial.write, image_stego._Spatial.render = _WRITE, _RENDER
        if keep_tiles is not None:
            image_stego._Spatial._keep_tiles = keep_tiles


def _changes(self, data, seed, header):
    """Run Member 1's own write step and return the values it changed and what they were before."""
    if not hasattr(self, "m5_cover"):
        self.m5_cover = self.rgb.copy()
    before = self.rgb.copy()
    _WRITE(self, data, seed, header)                              # matrix embedding, busy tiles, route
    changed = np.flatnonzero(self.rgb != before)
    return changed, before[changed]


@contextmanager
def flips():
    """Inside this block, image_stego.embed() flips the last bit of each value it changes (the team's
    method before the ±1 suggestion), whichever version of Member 1's code is installed."""

    def write(self, data, seed, header=False):
        changed, values = _changes(self, data, seed, header)
        self.rgb[changed] = values ^ 1

    with _patched(write, _RENDER):
        yield


@contextmanager
def plus_minus_one(rng: np.random.Generator, safe: bool = True, log: list | None = None):
    """Inside this block, image_stego.embed() changes values by +1 or -1 instead of flipping.

    Member 1's own write step still chooses which values change (matrix embedding, busy tiles,
    route); only the kind of change differs. Member 1's file is not modified, and everything is
    put back when the block ends.
    With safe=True, tiles that the reader would no longer pick get flips instead of ±1, so the
    picture is still read correctly by the unchanged reader. log, if given, collects for each
    picture how many values changed and how many of them had to be turned back into flips."""

    def write(self, data, seed, header=False):
        changed, values = _changes(self, data, seed, header)
        values = values.astype(np.int16)
        step = rng.choice(np.array([-1, 1], np.int16), size=changed.size)
        step[values == 0], step[values == 255] = 1, -1
        self.rgb[changed] = (values + step).astype(np.uint8)    # same last bit as a flip

    def render(self, fmt):
        forced = 0
        cover = getattr(self, "m5_cover", None)
        if safe and cover is not None:
            while True:
                lost = np.setdiff1d(self.indices, _reader_values(self), assume_unique=True)
                # Tiles the reader would no longer pick: turn their ±1 changes back into flips,
                # which gives those tiles back their original texture score.
                moved = lost[(self.rgb[lost] != cover[lost]) & (self.rgb[lost] != (cover[lost] ^ 1))]
                if moved.size == 0:
                    break                                        # all tiles kept (or nothing left to undo)
                forced += int(moved.size)
                self.rgb[moved] = cover[moved] ^ 1
        if log is not None and cover is not None:
            log.append({"changes": int(np.count_nonzero(self.rgb != cover)), "forced_to_flip": forced})
        return _RENDER(self, fmt)

    with _patched(write, render):
        yield


def embed_pixels(pixels: np.ndarray, message: bytes) -> np.ndarray:
    result = image_stego.embed(to_bytes(common.Image.fromarray(pixels)), message)   # checks the result itself
    return np.asarray(to_image(result.image).convert("RGB"))


# =================================================================== experiment

def message_bytes(pixels: np.ndarray, rate: float) -> int:
    grey = np.array_equal(pixels[:, :, 0], pixels[:, :, 1]) and np.array_equal(pixels[:, :, 1], pixels[:, :, 2])
    return int(rate * (pixels[:, :, 0].size if grey else pixels.size) / 8)


def auc(clean: list[float], stego: list[float]) -> float:
    """Chance that a random stego picture scores higher than a random clean one (ties count half)."""
    clean_values, stego_values = np.asarray(clean), np.asarray(stego)
    higher = (stego_values[:, None] > clean_values[None, :]).sum()
    ties = (stego_values[:, None] == clean_values[None, :]).sum()
    return float((higher + 0.5 * ties) / (clean_values.size * stego_values.size))


def run(tiles: dict[str, np.ndarray], rng: np.random.Generator) -> tuple[list[dict], list[dict]]:
    clean = {name: scores(pixels) for name, pixels in tiles.items()}
    detection, working = [], []
    for rate in RATES:
        made = {FLIPS: [], SAFE: []}
        refused = {FLIPS: 0, SIMPLE: 0, SAFE: 0}
        log: list[dict] = []
        for name, pixels in tiles.items():
            message = rng.integers(0, 256, message_bytes(pixels, rate), dtype=np.uint8).tobytes()
            with flips():
                made[FLIPS].append(scores(embed_pixels(pixels, message)))
            with plus_minus_one(rng, safe=False):
                try:
                    embed_pixels(pixels, message)
                except image_stego.StegoError:
                    refused[SIMPLE] += 1
            with plus_minus_one(rng, safe=True, log=log):
                try:
                    made[SAFE].append(scores(embed_pixels(pixels, message)))
                except image_stego.StegoError:
                    refused[SAFE] += 1
        changes = sum(entry["changes"] for entry in log)
        working.append({
            "bits_per_colour_value": rate,
            "pictures": len(tiles),
            "refused_flips": refused[FLIPS],
            "refused_simple_plus_minus": refused[SIMPLE],
            "refused_safe_plus_minus": refused[SAFE],
            "share_of_changes_turned_back_into_flips": round(sum(e["forced_to_flip"] for e in log) / changes, 4) if changes else "",
        })
        for method, stego in made.items():
            for detector in DETECTORS:
                detection.append({
                    "bits_per_colour_value": rate,
                    "method": method,
                    "detector": detector,
                    "auc": round(auc([clean[n][detector] for n in tiles], [s[detector] for s in stego]), 3),
                })
    return detection, working


# ======================================================================== chart

def chart(rows: list[dict], rate: float):
    import charts

    figure, axes = charts.new_chart(
        "±1 changes hide the team's pictures from the four classic detectors",
        f"Detection AUC on 51 photo tiles, message of {rate:g} bits per colour value (nearly full); "
        "dashed line = guessing (0.5), 1.0 = always caught", width=10.4, height=4.6)
    x = np.arange(len(DETECTORS))
    for offset, method, colour in ((-0.2, FLIPS, charts.ORANGE), (0.2, SAFE, charts.BLUE)):
        values = [next(r["auc"] for r in rows if r["bits_per_colour_value"] == rate and r["method"] == method
                       and r["detector"] == d) for d in DETECTORS]
        bars = axes.bar(x + offset, values, width=0.38, color=colour, label=method)
        for bar, value in zip(bars, values):
            axes.text(bar.get_x() + bar.get_width() / 2, value + 0.01, f"{value:.2f}", ha="center", va="bottom",
                      fontsize=8.5, color=charts.INK_SECONDARY)
    axes.axhline(0.5, color=charts.INK_MUTED, linewidth=1, linestyle=(0, (4, 3)))
    axes.set_xticks(x, ["Chi-square", "RS", "SPA", "WS", "HCF-COM\n(for ±1)", "Adjacency\nHCF-COM (for ±1)", "ALE\n(for ±1)"])
    axes.set_ylim(0, 1.05)
    charts.axis_labels(axes, "", "Detection AUC")
    charts.legend(axes, loc="upper right")
    figure.subplots_adjust(bottom=0.17)
    return charts.save(figure, common.RESULTS / "hardening_detection.png")


# ========================================================================= main

def main():
    import steganalysis

    rng = np.random.default_rng(632)
    tiles = steganalysis.photo_tiles()
    print(f"Hardening experiment: {len(tiles)} photo tiles, team's method with flips, simple ±1 and safe ±1.")
    detection, working = run(tiles, rng)
    common.write_table("hardening_works", working)
    common.print_table("Does it still work? Pictures refused by embed()'s own check", working)
    common.write_table("hardening_detection", detection)
    common.print_table("Detection AUC: flips against safe ±1", detection)
    print("\nChart:", chart(detection, RATES[-1]).name)
    print('All tables and the chart are in the "results" folder.')


if __name__ == "__main__":
    main()
