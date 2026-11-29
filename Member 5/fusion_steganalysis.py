"""Fusion experiment: all the classic detectors together, combined by a learned classifier.

Each classic detector looks at one kind of trace: chi-square at value pairs read from the top-left,
RS, SPA and WS at the 2k <-> 2k+1 pattern of flipped last bits, HCF-COM, adjacency HCF-COM and ALE at
the smoothing that +-1 changes cause. An attacker does not have to choose one. This experiment gives
the seven scores of every picture to a Fisher linear discriminant (Fisher, 1936; the base learner of
the ensemble classifiers of Kodovsky, Fridrich and Holub, IEEE TIFS 2012), which learns from clean
and stego pictures how to weigh them, and compares it with the best single detector.

Pictures: 128 x 128 tiles of the 15 scikit-image photos (at most 24 per photo, so that one large photo
does not dominate). Testing is done by photo: the photos are split into 5 groups, the classifier
learns on 4 groups and is tested on the fifth, so it never sees a test photo while learning, and a
clean tile and its stego version are always on the same side.

Hiding methods, at 0.05, 0.1 and 0.2 hidden bits per colour value (capped at what the team's method
can hold in a tile, the same number of bytes for every method): plain LSB at random positions, the
team's method with flips, and the team's method with safe +-1 (see hardening.py).

Run from the "Member 5" folder:
    python fusion_steganalysis.py
A table and a chart are saved in the "results" folder.
"""
from __future__ import annotations

import numpy as np

import common
import hardening
import steganalysis
from detect import ale_score, chi_square_scan_score, rs_estimate, spa_estimate, ws_estimate

SIZE = 128
PER_PHOTO = 24
FOLDS = 5
RATES = (0.05, 0.10, 0.20)
PLAIN = "Plain LSB (random)"
FLIPS = "Team's method (flips)"
SAFE = "Team's method (safe ±1)"
METHODS = (PLAIN, FLIPS, SAFE)
DETECTORS = ("Chi-square", "RS analysis", "SPA", "WS", "HCF-COM", "Adjacency HCF-COM", "ALE")


def features(pixels: np.ndarray) -> np.ndarray:
    """The seven classic detector scores of one picture (higher = more suspicious for each)."""
    return np.array([chi_square_scan_score(pixels), rs_estimate(pixels), spa_estimate(pixels), ws_estimate(pixels),
                     hardening.hcf_com_score(pixels), hardening.adjacency_hcf_score(pixels), ale_score(pixels)])


# ===================================================================== classifier

class FisherDiscriminant:
    """Fisher linear discriminant: the direction w = (S_w + ridge I)^-1 (mean_stego - mean_clean) on
    standardised features, where S_w is the within-class scatter. A score is the projection on w."""

    def __init__(self, ridge: float = 1e-3):
        self.ridge = ridge

    def fit(self, clean: np.ndarray, stego: np.ndarray) -> "FisherDiscriminant":
        both = np.vstack([clean, stego])
        self.mean, self.scale = both.mean(axis=0), both.std(axis=0) + 1e-12
        c, s = (clean - self.mean) / self.scale, (stego - self.mean) / self.scale
        scatter = np.cov(c, rowvar=False) * (len(c) - 1) + np.cov(s, rowvar=False) * (len(s) - 1)
        scatter = np.atleast_2d(scatter) + self.ridge * len(both) * np.eye(both.shape[1])
        self.w = np.linalg.solve(scatter, s.mean(axis=0) - c.mean(axis=0))
        return self

    def score(self, x: np.ndarray) -> np.ndarray:
        return ((np.atleast_2d(x) - self.mean) / self.scale) @ self.w


def photo_folds(names: list[str], folds: int = FOLDS) -> list[set[str]]:
    """Split the photos (not the tiles) into groups of about equal size, in a fixed order."""
    photos = sorted({steganalysis.photo_of(n) for n in names})
    return [set(photos[k::folds]) for k in range(folds)]


# ===================================================================== experiment

def message_size(pixels: np.ndarray, rate: float) -> int:
    """Bytes for the rate, but never more than the team's method can hold in this tile (a black-and-white
    128 x 128 tile holds a little less than 0.2 bits per value once the 43-byte header is counted).
    All three methods hide the same number of bytes, so the comparison stays fair."""
    codec = common.image_stego._prepare(common.to_bytes(common.Image.fromarray(pixels)), "PNG")[0]
    return min(hardening.message_bytes(pixels, rate), codec.max_body() - 4)


def stego_version(method: str, pixels: np.ndarray, rate: float, rng: np.random.Generator) -> np.ndarray:
    values = steganalysis._values(pixels)
    size = message_size(pixels, rate)
    if method == PLAIN:
        out = steganalysis.random_lsb(values, size * 8, rng)
        return np.stack([out] * 3, axis=-1) if out.ndim == 2 else out
    message = rng.integers(0, 256, size, dtype=np.uint8).tobytes()
    block = hardening.flips() if method == FLIPS else hardening.plus_minus_one(rng)
    with block:
        return hardening.embed_pixels(pixels, message)


def evaluate(names: list[str], clean: np.ndarray, stego: np.ndarray) -> dict[str, tuple[float, float]]:
    """Mean and spread over the photo folds of the AUC of every single detector and of the fusion."""
    results: dict[str, list[float]] = {d: [] for d in DETECTORS + ("Fusion",)}
    photos = np.array([steganalysis.photo_of(n) for n in names])
    for test_photos in photo_folds(names):
        test = np.isin(photos, list(test_photos))
        if not test.any() or test.all():
            continue
        model = FisherDiscriminant().fit(clean[~test], stego[~test])
        results["Fusion"].append(hardening.auc(model.score(clean[test]), model.score(stego[test])))
        for k, detector in enumerate(DETECTORS):
            results[detector].append(hardening.auc(clean[test, k], stego[test, k]))
    return {d: (float(np.mean(v)), float(np.std(v))) for d, v in results.items()}


def run(rng: np.random.Generator, per_photo: int = PER_PHOTO) -> list[dict]:
    tiles = steganalysis.photo_tiles(SIZE, per_photo)
    names = list(tiles)
    clean = np.array([features(tiles[n]) for n in names])
    rows = []
    for rate in RATES:
        for method in METHODS:
            stego = np.array([features(stego_version(method, tiles[n], rate, rng)) for n in names])
            measured = evaluate(names, clean, stego)
            best = max(DETECTORS, key=lambda d: measured[d][0])
            rows.append({"bits_per_colour_value": rate, "method": method, "pictures": len(names),
                         "fusion_auc": round(measured["Fusion"][0], 3), "fusion_spread": round(measured["Fusion"][1], 3),
                         "best_single_detector": best, "best_single_auc": round(measured[best][0], 3),
                         **{f"auc_{d}": round(measured[d][0], 3) for d in DETECTORS}})
    return rows


# ========================================================================= chart

def chart(rows: list[dict]):
    import charts

    figure, axes = charts.new_chart(
        "Combining the 7 classic detectors does not beat WS alone; safe ±1 stays at guessing",
        "Detection AUC on photo tiles never seen while learning (0.5 = guessing): the learned fusion of 7 detectors "
        "against the best single one", width=9.6, height=5.4)
    colours = {PLAIN: charts.ORANGE, FLIPS: charts.BLUE, SAFE: "#1baf7a"}
    for method in METHODS:
        points = [r for r in rows if r["method"] == method]
        x = [r["bits_per_colour_value"] for r in points]
        charts.line(axes, x, [r["fusion_auc"] for r in points], colours[method], f"{method}: fusion")
        axes.plot(x, [r["best_single_auc"] for r in points], color=colours[method], linewidth=1.5, linestyle=(0, (4, 3)),
                  label=f"{method}: best single detector")
    axes.axhline(0.5, color=charts.INK_MUTED, linewidth=0.8)
    axes.set_xscale("log")
    axes.set_xticks(RATES, [f"{r:g}" for r in RATES])
    axes.minorticks_off()
    axes.set_ylim(0.4, 1.02)
    charts.axis_labels(axes, "Hidden bits per colour value", "Detection AUC")
    handles, labels = axes.get_legend_handles_labels()
    box = figure.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=8.5, handlelength=2.2)
    for text in box.get_texts():
        text.set_color(charts.INK_SECONDARY)
    figure.subplots_adjust(bottom=0.27)
    return charts.save(figure, common.RESULTS / "fusion_detection.png")


def main():
    rows = run(np.random.default_rng(455))
    common.write_table("fusion_detection", rows)
    common.print_table("Fusion of the 7 classic detectors against the best single detector",
                       rows, ["bits_per_colour_value", "method", "pictures", "fusion_auc", "fusion_spread",
                              "best_single_detector", "best_single_auc"])
    print("\nChart:", chart(rows).name)


if __name__ == "__main__":
    main()
