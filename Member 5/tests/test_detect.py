"""Automated tests for detect.py, the detectors behind "Can it be detected?" in the Testing tab.

They check that each detector finds what it is built for, that clean pictures and texts are
not flagged, and that the panel's two routes work. The pictures come from the team's real
code (Member 1's embed), the website's gallery, and the real photos of scikit-image.

Run from the "Member 5" folder:
    python -m unittest tests.test_detect -v
"""
from __future__ import annotations

import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

import common  # noqa: E402  (puts Member 1, 2 and 3 on the path)
import detect  # noqa: E402
from common import image_stego, text_stega, to_bytes  # noqa: E402

PASSWORD = "pw-test-1"


def photo_tile(name="astronaut", size=256) -> np.ndarray:
    """A real photo from scikit-image (no download)."""
    try:
        import skimage.data
    except ImportError:
        raise unittest.SkipTest("scikit-image is not installed (pip install -r requirements.txt)")
    image = np.asarray(getattr(skimage.data, name)())[:size, :size]
    return np.stack([image] * 3, axis=-1) if image.ndim == 2 else image[:, :, :3].copy()


def png(pixels: np.ndarray) -> bytes:
    return to_bytes(common.Image.fromarray(pixels.squeeze()))


def step(report: dict, words: str) -> dict:
    return next(s for s in report["steps"] if words in s["title"])


def plain_lsb(pixels: np.ndarray, share: float, seed=1) -> np.ndarray:
    """Textbook LSB: overwrite the last bits of the first share of values, from the top-left."""
    flat = pixels.reshape(-1).copy()
    n = int(share * flat.size)
    flat[:n] = (flat[:n] & 0xFE) | np.random.default_rng(seed).integers(0, 2, n, dtype=np.uint8)
    return flat.reshape(pixels.shape)


class DetectorTests(unittest.TestCase):
    def test_ws_estimates_the_hidden_share(self):
        tile = photo_tile()
        self.assertLess(abs(detect.ws_estimate(tile)), 0.06)
        rng = np.random.default_rng(2)
        for share in (0.25, 0.5):
            flat = tile.reshape(-1).copy()
            chosen = rng.choice(flat.size, int(share * flat.size), replace=False)
            flat[chosen] = (flat[chosen] & 0xFE) | rng.integers(0, 2, chosen.size, dtype=np.uint8)
            with self.subTest(share=share):
                self.assertAlmostEqual(detect.ws_estimate(flat.reshape(tile.shape)), share, delta=0.08)

    def test_ws_ignores_values_at_the_ends_of_the_range(self):
        # A dark noisy picture: 40% of the values are 0. They cannot be predicted below 0, so without
        # the fix WS read about 0.8 here, as if most values carried a hidden bit.
        dark = np.clip(np.random.default_rng(5).normal(1.5, 2, (256, 256)), 0, 255).astype(np.uint8)
        self.assertLess(detect.ws_estimate(np.stack([dark] * 3, axis=-1)), 0.06)

    def test_ale_sees_the_smoothing_of_plus_minus_one(self):
        # A picture whose histogram has sharp peaks (every 4th value): +-1 changes spread each peak to its
        # neighbours, so the peaks get smaller and the ALE score (minus the amplitude) goes up.
        rng = np.random.default_rng(4)
        spiky = (rng.integers(1, 63, (128, 128, 1)) * 4).astype(np.int16)
        noisy = np.clip(spiky + rng.choice([-1, 0, 1], spiky.shape), 0, 255).astype(np.uint8)
        self.assertGreater(detect.ale_score(noisy), detect.ale_score(spiky.astype(np.uint8)) + 0.5)
        flat_histogram = np.arange(256, dtype=np.uint8).repeat(64).reshape(128, 128, 1)
        self.assertEqual(detect.ale_score(flat_histogram), 0.0)          # no peaks or dips at all
        self.assertAlmostEqual(detect._ale(np.array([0, 5, 0, 5, 0], float)), 30.0)   # 10 + 10 + 10

    def test_own_chi_square_formula_matches_scipy(self):
        try:
            from scipy.stats import chi2
        except ImportError:
            self.skipTest("SciPy is not installed")
        for statistic, dof in ((0.5, 1), (10.0, 5), (250.0, 255), (300.0, 255), (420.0, 255), (5.0, 120)):
            with self.subTest(statistic=statistic, dof=dof):
                self.assertAlmostEqual(detect._chi2_sf(statistic, dof), float(chi2.sf(statistic, dof)), places=9)

    def test_chi_square_probability_on_known_histograms(self):
        pairs = np.repeat(np.arange(256, dtype=np.uint8), 50)          # every pair (2k, 2k+1) exactly equal
        self.assertAlmostEqual(detect.chi_square_p(pairs), 1.0)          # looks fully embedded
        only_even = np.repeat(np.arange(0, 256, 2, dtype=np.uint8), 50)  # no odd value at all
        self.assertLess(detect.chi_square_p(only_even), 1e-6)            # nothing like embedding
        try:
            from scipy.stats import chi2
        except ImportError:
            self.skipTest("SciPy is not installed")
        values = plain_lsb(photo_tile(), 0.3).reshape(-1)[:20_000]
        statistic, categories = 0.0, 0                                   # the formula written out by hand
        for k in range(128):
            even, odd = int(np.sum(values == 2 * k)), int(np.sum(values == 2 * k + 1))
            if (even + odd) / 2 > 4:
                statistic += (even - (even + odd) / 2) ** 2 / ((even + odd) / 2)
                categories += 1
        self.assertAlmostEqual(detect.chi_square_p(values), float(chi2.sf(statistic, categories - 1)), places=9)

    def test_visual_attack_is_a_picture_of_the_last_bits(self):
        tile = photo_tile()
        uri = detect.lsb_plane_png(tile)
        self.assertTrue(uri.startswith("data:image/png;base64,"))
        import base64
        shown = np.asarray(common.Image.open(io.BytesIO(base64.b64decode(uri.split(",", 1)[1]))))
        np.testing.assert_array_equal(shown, (tile & 1) * 255)
        grey = detect.lsb_plane_png(tile[:, :, :1])                       # a grey picture has one channel
        self.assertEqual(common.Image.open(io.BytesIO(base64.b64decode(grey.split(",", 1)[1]))).mode, "L")

    def test_experiment_and_panel_use_the_same_detectors(self):
        try:
            import steganalysis
        except ImportError as error:
            self.skipTest(f"steganalysis needs scikit-image and matplotlib: {error}")
        self.assertIs(steganalysis.ws_estimate, detect.ws_estimate)
        self.assertIs(steganalysis.rs_estimate, detect.rs_estimate)
        self.assertIn("WS", steganalysis.DETECTORS)


class PictureCheckTests(unittest.TestCase):
    def test_our_own_header_is_found_with_or_without_a_password(self):
        cover = png(photo_tile())
        locked = detect.check_picture(image_stego.embed(cover, "x" * 30, password=PASSWORD).image)
        self.assertEqual(step(locked, "Our own format")["outcome"], "found")
        self.assertIn("password-locked", step(locked, "Our own format")["detail"])
        self.assertIn("30 bytes", step(locked, "Our own format")["detail"])
        self.assertEqual(locked["verdict"]["outcome"], "found")
        unlocked = detect.check_picture(image_stego.embed(cover, "hello").image)
        self.assertIn("no password", step(unlocked, "Our own format")["detail"])

    def test_split_halves_and_spread_pieces_are_named(self):
        try:
            import extras
        except ImportError:
            self.skipTest("Member 3's extras.py is not in the repository")
        cover = png(photo_tile())
        half = image_stego.embed(cover, extras.split_secret(b"two halves")[1]).image
        self.assertIn("half 2 of a split message", step(detect.check_picture(half), "Our own format")["detail"])
        piece = extras.chain_pieces(b"x" * 100, [60, 60, 60])[1][1]
        spread = image_stego.embed(cover, piece).image
        self.assertIn("piece 2 of 3", step(detect.check_picture(spread), "Our own format")["detail"])

    def test_black_and_white_files_are_checked(self):
        grey = png(photo_tile("camera")[:, :, 0])                           # a real one-channel file
        self.assertEqual(detect.check_picture(grey)["verdict"]["outcome"], "none")
        stego = image_stego.embed(grey, "from a grey photo").image          # Hide keeps grey pictures grey
        self.assertEqual(common.Image.open(io.BytesIO(stego)).mode, "L")
        self.assertEqual(detect.check_picture(stego)["verdict"]["outcome"], "found")

    def test_a_locked_jpeg_gives_its_real_length(self):
        if not common.jpeg_ready():
            self.skipTest("Member 1's JPEG mode does not work on this computer")
        jpeg = image_stego.embed(png(photo_tile()), "y" * 30, password=PASSWORD, output_format="JPEG").image
        self.assertIn("of 30 bytes", step(detect.check_picture(jpeg), "Our own format")["detail"])

    def test_too_large_and_16_bit_pictures_are_refused_clearly(self):
        for size in ((20_000, 20_000), (13_000, 100), (6_000, 5_000)):
            with self.subTest(size=size), self.assertRaisesRegex(ValueError, "too large"):
                detect.check_picture(to_bytes(common.Image.new("L", size)))
        sixteen = io.BytesIO()
        common.Image.fromarray(photo_tile("camera")[:, :, 0].astype(np.uint16) * 256).save(sixteen, "PNG")
        with self.assertRaisesRegex(ValueError, "16-bit"):
            detect.check_picture(sixteen.getvalue())

    def test_a_clean_photo_is_not_flagged(self):
        report = detect.check_picture(png(photo_tile()))
        self.assertEqual(step(report, "Our own format")["outcome"], "none")
        self.assertEqual(report["verdict"]["outcome"], "none")

    def test_plain_lsb_is_caught_by_the_statistical_detectors(self):
        report = detect.check_picture(png(plain_lsb(photo_tile(), 0.5)))
        self.assertEqual(report["verdict"]["outcome"], "likely")
        strong = [s["title"] for s in report["steps"] if s.get("level") == "strong"]
        self.assertGreaterEqual(len(strong), 3, strong)

    def test_a_gallery_picture_is_compared_with_its_public_original(self):
        ocean = common.GALLERY / "01-beach.png"
        if not ocean.exists():
            self.skipTest("Member 3's gallery pictures are not in the repository")
        clean = detect.check_picture(ocean.read_bytes())
        self.assertIn("exact copy", step(clean, "Known cover")["detail"])
        self.assertNotIn(clean["verdict"]["outcome"], ("found", "likely"))   # a clean gallery photo is not flagged by RS, SPA or WS
        stego = detect.check_picture(image_stego.embed(ocean.read_bytes(), "tiny", password=PASSWORD).image)
        cover_step = step(stego, "Known cover")
        self.assertEqual(cover_step["outcome"], "found")
        self.assertIn("Beach", cover_step["detail"])

    def test_grey_picture_with_colour_noise_is_found(self):
        grey = photo_tile("camera")
        for rows in (10, 100):                           # 100 values, then a third of the picture, one level off
            noisy = grey.copy()
            noisy[10:10 + rows, 10:110, 1] ^= 1
            with self.subTest(rows=rows):
                self.assertEqual(step(detect.check_picture(png(noisy)), "Black-and-white")["outcome"], "found")
        self.assertEqual(step(detect.check_picture(png(grey)), "Black-and-white")["outcome"], "none")
        self.assertEqual(step(detect.check_picture(png(photo_tile())), "Black-and-white")["outcome"], "none")

    def test_jpeg_files_get_a_warning(self):
        jpeg = to_bytes(common.Image.fromarray(photo_tile()), "JPEG", quality=90)
        report = detect.check_picture(jpeg)
        self.assertIn("JPEG files are not suited", step(report, "RS analysis")["detail"])

    def test_files_that_cannot_be_checked(self):
        for data in (b"", b"not a picture", png(photo_tile()[:8, :8])):
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                detect.check_picture(data)


class AttackerToolTests(unittest.TestCase):
    """The size estimate, the comparison with an original and the censor's wipe."""

    def estimate(self, report: dict) -> dict:
        return next(s for s in report["steps"] if s["kind"] == "estimate")

    def test_size_estimate_matches_a_spread_plain_lsb_message(self):
        tile = photo_tile()
        flat = tile.reshape(-1).copy()
        rng = np.random.default_rng(3)
        chosen = rng.choice(flat.size, flat.size // 2, replace=False)
        flat[chosen] = (flat[chosen] & 0xFE) | rng.integers(0, 2, chosen.size, dtype=np.uint8)
        value = self.estimate(detect.check_picture(png(flat.reshape(tile.shape))))["value"]
        estimated = int(value.split()[1].replace(",", ""))
        self.assertAlmostEqual(estimated, flat.size // 2 // 8, delta=0.25 * flat.size // 2 // 8)
        self.assertNotIn("value", self.estimate(detect.check_picture(png(tile))))         # clean: no estimate

    def test_comparison_with_the_original(self):
        tile = photo_tile()
        cover = png(tile)
        stego = image_stego.embed(cover, "compare me", password=PASSWORD).image
        compared = step(detect.check_picture(stego, original=cover), "Compared with the original")
        self.assertEqual(compared["outcome"], "found")
        self.assertIn("each by exactly 1", compared["detail"])
        self.assertTrue(compared["image"].startswith("data:image/png;base64,"))
        same = step(detect.check_picture(cover, original=cover), "Compared with the original")
        self.assertEqual(same["outcome"], "none")
        jpeg = to_bytes(common.Image.fromarray(tile), "JPEG", quality=80)
        edited = step(detect.check_picture(jpeg, original=cover), "Compared with the original")
        self.assertEqual(edited["outcome"], "unclear")
        self.assertIn("cannot tell", edited["detail"])
        by_two = tile.copy()
        by_two[5, 5, 0] = by_two[5, 5, 0] + 2 if by_two[5, 5, 0] < 250 else by_two[5, 5, 0] - 2
        self.assertEqual(step(detect.check_picture(png(by_two), original=cover), "Compared with the original")["outcome"], "unclear")
        other = step(detect.check_picture(stego, original=png(tile[:128])), "Compared with the original")
        self.assertIn("cannot be compared", other["detail"])
        with self.assertRaisesRegex(ValueError, "The original"):
            detect.check_picture(stego, original=b"not a picture")

    def test_a_phone_photo_original_is_turned_upright_first(self):
        tile = photo_tile()[:, :200]                                     # 256 high, 200 wide
        sideways = common.Image.fromarray(np.ascontiguousarray(np.rot90(tile, -1)))   # stored lying down
        exif = sideways.getexif()
        exif[274] = 6                                                    # "rotate 90 degrees to show"
        buffer = io.BytesIO()
        sideways.save(buffer, "PNG", exif=exif)
        stego = image_stego.embed(buffer.getvalue(), "upright").image   # the Hide page turns it upright
        compared = step(detect.check_picture(stego, original=buffer.getvalue()), "Compared with the original")
        self.assertEqual(compared["outcome"], "found")

    def test_grey_values_are_counted_once(self):
        grey = photo_tile("camera")[:, :, 0]
        stego = image_stego.embed(png(grey), "grey").image
        changed = np.count_nonzero(np.asarray(common.Image.open(io.BytesIO(stego))) != grey)
        compared = step(detect.check_picture(stego, original=png(np.stack([grey] * 3, axis=-1))), "Compared with the original")
        self.assertIn(f"{changed:,} of {grey.size:,} values", compared["detail"])

    def test_blind_heatmap_finds_plain_lsb_in_part_of_a_picture(self):
        tile = photo_tile(size=512)
        marked = tile.copy()
        top = marked[:256].reshape(-1)
        top[:] = (top & 0xFE) | np.random.default_rng(5).integers(0, 2, top.size, dtype=np.uint8)   # top half, every value
        scores = detect.heat_scores(marked)
        self.assertGreater(scores[: scores.shape[0] // 2].mean(), scores[scores.shape[0] // 2:].mean() + 0.4)
        uri, hot = detect.heatmap_png(tile)
        self.assertTrue(uri.startswith("data:image/png;base64,"))
        self.assertLess(hot, 0.1)                                         # a clean photo: few hot blocks
        self.assertIn("heatmap", step(detect.check_picture(png(tile)), "heatmap")["title"])

    def test_change_map_marks_exactly_the_changed_pixels(self):
        tile = photo_tile()[:64, :64]
        changed = tile.copy()
        changed[10, 20, 1] ^= 1
        import base64
        uri = detect.change_map_png(changed, tile)
        shown = np.asarray(common.Image.open(io.BytesIO(base64.b64decode(uri.split(",", 1)[1]))))
        red = np.all(shown == (235, 64, 52), axis=2)
        self.assertEqual(sorted(zip(*np.nonzero(red))), [(y, x) for y in (9, 10, 11) for x in (19, 20, 21)])

    def test_gallery_change_comes_with_a_map(self):
        ocean = common.GALLERY / "01-beach.png"
        if not ocean.exists():
            self.skipTest("Member 3's gallery pictures are not in the repository")
        stego = image_stego.embed(ocean.read_bytes(), "map me").image
        self.assertIn("image", step(detect.check_picture(stego), "Known cover"))
        capacity = image_stego._prepare(ocean.read_bytes(), "PNG")[0].max_body() - 4
        full = image_stego.embed(ocean.read_bytes(), b"\xa5" * capacity).image     # more than 5% of the values change
        self.assertEqual(step(detect.check_picture(full), "Known cover")["outcome"], "found")

    def test_wipe_destroys_a_locked_message_invisibly(self):
        tile = photo_tile()
        stego = image_stego.embed(png(tile), "wipe me", password=PASSWORD).image
        wiped = detect.wipe_picture(stego, seed=1)
        import base64
        data = base64.b64decode(wiped["image"].split(",", 1)[1])
        with self.assertRaises(image_stego.StegoError):
            image_stego.extract(data, password=PASSWORD)
        self.assertIn("Before: locked message. After: nothing", step(wiped, "reader")["detail"])
        self.assertEqual(step(wiped, "reader")["outcome"], "gone")
        before = np.asarray(common.Image.open(io.BytesIO(stego))).astype(int)
        after = np.asarray(common.Image.open(io.BytesIO(data))).astype(int)
        self.assertLessEqual(int(np.abs(after - before).max()), 1)
        self.assertGreater(10 * np.log10(255 ** 2 / np.mean((after - before) ** 2)), 50)

    def test_wipe_keeps_grey_and_transparency(self):
        grey = image_stego.embed(png(photo_tile("camera")[:, :, 0]), "grey").image
        import base64
        out = common.Image.open(io.BytesIO(base64.b64decode(detect.wipe_picture(grey)["image"].split(",", 1)[1])))
        self.assertEqual(out.mode, "L")
        rgba = np.dstack([photo_tile(), np.full((256, 256), 255, np.uint8)])
        rgba[:20, :20, 3] = 0
        out = common.Image.open(io.BytesIO(base64.b64decode(detect.wipe_picture(png(rgba))["image"].split(",", 1)[1])))
        self.assertEqual(out.mode, "RGBA")
        np.testing.assert_array_equal(np.asarray(out)[:, :, 3], rgba[:, :, 3])

    def test_a_wiped_picture_reads_as_full_of_hidden_data(self):
        import base64
        wiped = base64.b64decode(detect.wipe_picture(png(photo_tile()), seed=2)["image"].split(",", 1)[1])
        pixels = np.asarray(common.Image.open(io.BytesIO(wiped)))
        self.assertGreater(detect.spa_estimate(pixels), 0.5)
        self.assertGreater(detect.ws_estimate(pixels), 0.5)

    def test_a_grey_picture_stored_as_colour_stays_grey_after_the_wipe(self):
        import base64
        grey = np.stack([photo_tile("camera")[:, :, 0]] * 3, axis=-1)
        out = common.Image.open(io.BytesIO(base64.b64decode(detect.wipe_picture(png(grey))["image"].split(",", 1)[1])))
        self.assertEqual(out.mode, "L")

    def test_tiny_pictures_are_not_judged_by_statistics(self):
        tiny = plain_lsb(photo_tile()[:24, :24], 1.0)
        report = detect.check_picture(png(tiny))
        self.assertNotIn(report["verdict"]["outcome"], ("likely",))
        self.assertIn("too small", step(report, "RS analysis")["detail"])

    def test_wipe_keeps_palette_transparency(self):
        import base64
        palette = common.Image.fromarray(photo_tile()).convert("P")
        palette.info["transparency"] = 0
        out = common.Image.open(io.BytesIO(base64.b64decode(detect.wipe_picture(to_bytes(palette))["image"].split(",", 1)[1])))
        self.assertEqual(out.mode, "RGBA")
        self.assertTrue((np.asarray(out)[:, :, 3] == 0).any())

    def test_the_jpeg_mode_survives_the_wipe(self):
        if not common.jpeg_ready():
            self.skipTest("Member 1's JPEG mode does not work on this computer")
        jpeg = image_stego.embed(png(photo_tile()), "robust", password=PASSWORD, output_format="JPEG").image
        reader = step(detect.wipe_picture(jpeg, seed=3), "reader")
        self.assertEqual(reader["outcome"], "found")
        self.assertIn("survived", reader["detail"])

    def test_a_damaged_message_still_shows_its_header(self):
        tile = photo_tile()
        stego = np.asarray(common.Image.open(io.BytesIO(image_stego.embed(png(tile), "x" * 2000).image))).copy()
        codec = image_stego._Spatial(common.Image.fromarray(stego))
        header = set(codec._indices(image_stego.HEADER_BYTES, image_stego._HSEED, True).reshape(-1).tolist())
        changed = [i for i in np.flatnonzero(stego.reshape(-1) != tile.reshape(-1)) if i not in header]
        stego.reshape(-1)[changed[:200]] = tile.reshape(-1)[changed[:200]]       # damage the message, not the header
        own = step(detect.check_picture(png(stego)), "Our own format")
        self.assertEqual(own["outcome"], "found")
        self.assertIn("damaged", own["detail"])

    def test_flipping_every_last_bit_does_not_wipe_matrix_embedding(self):
        # In each group of 7 values, 1 XOR 2 XOR ... XOR 7 = 0: inverting all seven last bits keeps the 3 hidden bits.
        stego = np.asarray(common.Image.open(io.BytesIO(image_stego.embed(png(photo_tile()), "still here").image)))
        self.assertEqual(image_stego.extract(png(stego ^ 1)), b"still here")

    def test_normal_writing_is_kept_and_hidden_channels_are_removed(self):
        for text in ("my 🐈‍⬛ and 🐦‍⬛", "قال تعالى ۝١ والعدد ؀١٢", "葛󠄀城", "ශ්‍රී ලංකා", "क्‍ष and क्‌ष", "🏳️‍🌈 🏴󠁧󠁢󠁷󠁬󠁳󠁿"):
            with self.subTest(text=text):
                self.assertEqual(detect.wipe_text(text)["text"], text)
                self.assertEqual(detect.check_text(text)["verdict"]["outcome"], "none")
        fake_flag = "🏴" + "".join(chr(0xE0000 + ord(c)) for c in "hi") + "\U000E007F"
        self.assertEqual(detect.wipe_text(fake_flag)["text"], "🏴")
        self.assertEqual(detect.wipe_text("a\u034fb\u3164c")["text"], "abc")
        self.assertEqual(detect.wipe_text("one  \rtwo\u2028three \t\u2028x")["text"], "one\rtwo\u2028three\u2028x")

    def test_wipe_text_removes_the_message_and_keeps_the_words(self):
        cover = "Hello there, see you at lunch tomorrow."
        text = text_stega.hide(cover, "secret") + " Тhе bаnk\u2002said ok \t\nFlag 🏴󠁧󠁢󠁳󠁣󠁴󠁿, family 👨‍👩‍👧, می‌خواهم"
        wiped = detect.wipe_text(text)
        self.assertEqual(wiped["text"], cover + " The bank said ok\nFlag 🏴󠁧󠁢󠁳󠁣󠁴󠁿, family 👨‍👩‍👧, می‌خواهم")
        self.assertIn("After: nothing", step(wiped, "reader")["detail"])
        self.assertEqual(detect.check_text(wiped["text"])["verdict"]["outcome"], "none")
        with self.assertRaises(ValueError):
            detect.wipe_text("")


class TextCheckTests(unittest.TestCase):
    COVER = "Hello there, see you at lunch tomorrow."

    def verdict(self, text: str) -> str:
        return detect.check_text(text)["verdict"]["outcome"]

    def test_our_own_text_format_is_found(self):
        cases = {"no password": text_stega.hide(self.COVER, "secret"),
                 "password": text_stega.hide(self.COVER, "secret", PASSWORD),
                 "Arabic": text_stega.hide("مرحبا كيف حالك اليوم", "secret")}
        for name, text in cases.items():
            with self.subTest(case=name):
                report = detect.check_text(text)
                self.assertEqual(step(report, "Our own format")["outcome"], "found")
                self.assertEqual(step(report, "Invisible characters")["level"], "strong")
        self.assertIn("password-locked", step(detect.check_text(cases["password"]), "Our own format")["detail"])
        # New messages are spread over the spaces, with the tags DS and DL.
        self.assertIn("(tag DS)", step(detect.check_text(cases["no password"]), "Our own format")["detail"])
        self.assertIn("(tag DL)", step(detect.check_text(cases["password"]), "Our own format")["detail"])
        # Zero-width characters left by another method also decode to some bytes, but not to one of our tags.
        other = "Look " + " ".join("​‌"[int(bit)] for bit in "00000100") + " here"
        self.assertEqual(step(detect.check_text(other), "Our own format")["outcome"], "none")

    def test_clean_texts_are_not_flagged(self):
        for text in (self.COVER, "Family 👨‍👩‍👧 photo attached", "می‌خواهم بروم",
                     "I love it ❤️", "Line one\nLine two\n", "Ça va très bien, merci beaucoup",
                     "Off to Edinburgh 🏴󠁧󠁢󠁳󠁣󠁴󠁿 and Cardiff 🏴󠁧󠁢󠁷󠁬󠁳󠁿", "Pride 🏳️‍🌈, ❤️‍🔥 and 👩‍❤️‍👨",
                     "Bonjour\u202f! Ça va\u202f? « Oui\u202f» : 10\u202f000\u00a0€\u202f; merci\u202f! Vraiment\u202f? Oui\u202f!",
                     "Copyright ©️ and ™️", "Hello there. ", "One line \r\nTwo lines\r\n",
                     "ภาษาไทย\u200bง่าย\u200bมาก", "\ufeffHello from a file", "co\u00adoperate", "مرحبا\u200f 123"):
            with self.subTest(text=text):
                self.assertEqual(self.verdict(text), "none")

    def test_other_text_tricks_are_found(self):
        cases = {
            "spaces and tabs at line ends": ("Line one \t \nLine two  \t\nLine three \t\t \nEnd", "Spaces and tabs"),
            "look-alike letters": ("Тhе bаnk said hello", "Look-alike"),
            "unusual spaces": ("Hello there see you at lunch today ok yes",
                               "Unusual space"),
            "tag characters": ("Hello" + "".join(chr(0xE0000 + ord(c)) for c in "secret"), "Unicode tag"),
            "spaces and tabs, as a web form sends them (CRLF)": ("Line one \t \r\nLine two  \t\r\nLine three \t\t \r\nEnd",
                                                                "Spaces and tabs"),
            "zero-width characters spread between words": ("a" + " word\u200b" * 20, "Invisible characters"),
        }
        for name, (text, title) in cases.items():
            with self.subTest(case=name):
                report = detect.check_text(text)
                self.assertEqual(step(report, title)["level"], "strong")
                self.assertEqual(report["verdict"]["outcome"], "likely")
        self.assertIn('"secret"', step(detect.check_text(cases["tag characters"][0]), "Unicode tag")["detail"])

    def test_one_sign_below_each_threshold_is_only_weak(self):
        cases = {
            "two lines ending with spaces": ("Line one  \nLine two  \nEnd", "Spaces and tabs"),
            "SNOW after the last word of a one-line text": ("A single long line of prose" + " \t \t  \t \t" * 3, "Spaces and tabs"),
            "one look-alike word": ("The bаnk said hello", "Look-alike"),
            "a few unusual spaces": ("Hello\u2002there\u2002see you", "Unusual space"),
            "one stray selector": ("Hello\ufe0e there", "Unicode tag"),
        }
        for name, (text, title) in cases.items():
            with self.subTest(case=name):
                report = detect.check_text(text)
                self.assertEqual(step(report, title)["level"], "weak")
                self.assertEqual(report["verdict"]["outcome"], "possible")

    def test_empty_text_is_refused(self):
        with self.assertRaises(ValueError):
            detect.check_text("")


class PanelRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import flask
        except ImportError:
            raise unittest.SkipTest("Flask is not installed")
        import member5
        app = flask.Flask(__name__)
        app.config.update(SECRET_KEY="detect-tests", TESTING=True)
        member5.init_app(app)
        cls.app = app

    def signed_in(self):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["uid"] = 1
        return client

    def test_routes_check_a_picture_and_a_text(self):
        client = self.signed_in()
        picture = image_stego.embed(png(photo_tile()), "via the panel").image
        answer = client.post("/api/testing/detect/picture", content_type="multipart/form-data",
                             data={"image": (io.BytesIO(picture), "stego.png")}).get_json()
        self.assertEqual(answer["verdict"]["outcome"], "found")
        answer = client.post("/api/testing/detect/text", data={"text": text_stega.hide(TextCheckTests.COVER, "x")}).get_json()
        self.assertEqual(answer["verdict"]["outcome"], "found")

    def test_wipe_and_original_routes(self):
        client = self.signed_in()
        cover = png(photo_tile())
        stego = image_stego.embed(cover, "route").image
        answer = client.post("/api/testing/detect/picture", content_type="multipart/form-data",
                             data={"image": (io.BytesIO(stego), "s.png"), "original": (io.BytesIO(cover), "o.png")}).get_json()
        self.assertEqual(step(answer, "Compared with the original")["outcome"], "found")
        answer = client.post("/api/testing/wipe/picture", content_type="multipart/form-data",
                             data={"image": (io.BytesIO(stego), "s.png")}).get_json()
        self.assertTrue(answer["image"].startswith("data:image/png;base64,"))
        answer = client.post("/api/testing/wipe/text", data={"text": text_stega.hide(TextCheckTests.COVER, "x")}).get_json()
        self.assertEqual(answer["text"], TextCheckTests.COVER)
        self.assertEqual(client.post("/api/testing/wipe/picture", data={}).status_code, 400)
        self.assertEqual(client.post("/api/testing/wipe/text", data={"text": ""}).status_code, 400)
        self.assertEqual(self.app.test_client().post("/api/testing/wipe/text", data={"text": "x"}).status_code, 401)

    def test_routes_refuse_bad_input_and_visitors(self):
        client = self.signed_in()
        self.assertEqual(client.post("/api/testing/detect/picture", data={}).status_code, 400)
        notes = {"image": (io.BytesIO(b"not a picture"), "notes.txt")}
        self.assertEqual(client.post("/api/testing/detect/picture", content_type="multipart/form-data",
                                     data=notes).status_code, 400)
        self.assertEqual(client.post("/api/testing/detect/text", data={"text": ""}).status_code, 400)
        self.assertEqual(client.post("/api/testing/detect/text", data={"text": "x" * 200_001}).status_code, 400)
        visitor = self.app.test_client()
        self.assertEqual(visitor.post("/api/testing/detect/text", data={"text": "x"}).status_code, 401)


class BrokenFileTests(unittest.TestCase):
    def test_a_broken_png_gives_a_clear_message(self):
        # A PNG whose second data chunk has a damaged name: Pillow raises SyntaxError while decoding it.
        pixels = np.random.default_rng(0).integers(0, 256, (200, 200, 3), dtype=np.uint8)
        data = to_bytes(common.Image.fromarray(pixels))
        second = data.index(b"IDAT", data.index(b"IDAT") + 4)
        broken = data[:second] + b"ID\x00T" + data[second + 4:]
        for check in (detect.check_picture, detect.wipe_picture):
            with self.subTest(check=check.__name__):
                with self.assertRaisesRegex(ValueError, "not a picture"):
                    check(broken)


if __name__ == "__main__":
    unittest.main()
