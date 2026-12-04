"""Automated tests for: neutral download names, the protected gallery, and the picture generator.

Run from the 'Member 3' folder:
    py -m unittest discover -s tests -v

No network is used: the AI services are replaced by stand-ins, and everything runs in a temporary database.
"""
import io
import os
import re
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_TMP = tempfile.TemporaryDirectory(prefix="stego-gentest-")
os.environ.setdefault("STEGO_DATA_DIR", _TMP.name)
os.environ.setdefault("STEGO_VERIFY_EMAIL", "0")
import app as website  # noqa: E402
import imagegen  # noqa: E402
import image_stego as img  # noqa: E402

GALLERY = ROOT / "static" / "gallery"
PASSWORD = "ExamplePassword123!"


def noisy_png(w=64, h=64, seed=1) -> bytes:
    rng = np.random.default_rng(seed)
    buf = io.BytesIO()
    Image.fromarray(rng.integers(0, 256, (h, w, 3), dtype=np.uint8)).save(buf, "PNG")
    return buf.getvalue()


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        website.app.config.update(TESTING=True)

    def setUp(self):
        website.attempts.clear()
        self.client = website.app.test_client()
        res = self.client.post("/api/auth/register", json={"handle": f"gen-{uuid.uuid4().hex[:8]}@example.com", "first_name": "Gen",
                                                           "last_name": "Test", "password": PASSWORD})
        assert res.status_code == 200 and res.get_json()["ok"], res.get_json()

    def hide(self, **fields):
        data = {"carrier": "image", "format": "PNG", "message": "a secret", "password": "pw-test-1", **fields}
        return self.client.post("/api/hide", data=data, content_type="multipart/form-data")


class DownloadNameTests(Base):
    def filename(self, res) -> str:
        return re.search(r'filename="?([^";]+)"?', res.headers["Content-Disposition"]).group(1)

    def test_a_single_picture_is_named_like_the_original_with_no_giveaway(self):
        res = self.hide(gallery="1")
        self.assertEqual(self.filename(res), "Beach-walk.png")
        res = self.hide(gallery="2", format="JPEG")
        self.assertEqual(self.filename(res), "Mother-and-daughter.jpg")

    def test_an_uploaded_picture_keeps_its_own_name(self):
        res = self.hide(image=(io.BytesIO(noisy_png()), "holiday photo.png"))
        self.assertEqual(self.filename(res), "holiday-photo.png")

    def test_split_pictures_have_plain_distinct_names(self):
        for gallery, gallery2, expected in (("1", "2", ["Beach-walk.png", "Mother-and-daughter.png"]), ("1", "1", ["Beach-walk.png", "Beach-walk-2.png"])):
            with self.subTest(gallery=gallery, gallery2=gallery2):
                body = self.hide(gallery=gallery, gallery2=gallery2, split="1").get_json()
                self.assertEqual([p["name"] for p in body["parts"]], expected)

    def test_spread_pictures_have_plain_distinct_names(self):
        message = "x" * 600                      # more than one 64 x 64 picture holds (269 bytes), less than three together
        body = self.hide(image=(io.BytesIO(noisy_png(64, 64, 1)), "a.png"), more_count="2", message=message,
                         image_m0=(io.BytesIO(noisy_png(64, 64, 2)), "a.png"), image_m1=(io.BytesIO(noisy_png(64, 64, 3)), "b.png")).get_json()
        self.assertEqual(len(body["parts"]), 3, body)
        names = [p["name"] for p in body["parts"]]
        self.assertEqual(len(names), len(set(names)), names)
        for name in names:
            self.assertNotRegex(name.lower(), r"stego|hidden|secret|-of-")

    def test_no_download_name_or_visible_label_says_stego(self):
        for path in (ROOT / "templates" / "index.html", ROOT / "static" / "app.js"):
            text = path.read_text(encoding="utf-8")
            for line in text.splitlines():
                if re.search(r"\.download\s*=|download=", line):
                    self.assertNotRegex(line.lower(), r"stego|hidden", f"{path.name}: {line.strip()}")

    def test_the_text_file_and_the_inbox_copy_have_plain_names(self):
        other_email = f"rec-{uuid.uuid4().hex[:8]}@example.com"
        other = website.app.test_client()
        other.post("/api/auth/register", json={"handle": other_email, "first_name": "R", "last_name": "T", "password": PASSWORD})
        res = self.client.post("/api/hide", data={"carrier": "text", "cover": "Hello there friend.", "message": "hi", "automatic": "1",
                                                  "recipient": other_email}, content_type="multipart/form-data")
        self.assertEqual(res.status_code, 200, res.get_json())
        inbox = other.get("/api/auto/inbox").get_json()["messages"]
        self.assertEqual(inbox[0]["file_name"], "text.txt")


class ProtectedGalleryTests(Base):
    def test_full_size_originals_and_thumbnails_are_not_served_as_static_files(self):
        anonymous = website.app.test_client()
        for client in (self.client, anonymous):
            for name in ("01-beach.png", "thumb-01-beach.png", "index.json"):
                self.assertEqual(client.get(f"/static/gallery/{name}").status_code, 404, name)
        self.assertEqual(self.client.get("/static/app.css").status_code, 200)           # other static files still work

    def test_the_gallery_list_points_only_at_protected_addresses(self):
        for item in self.client.get("/api/gallery").get_json()["items"]:
            if not item["own"]:
                self.assertEqual(item["url"], f"/gallery/{item['id']}/preview")
                self.assertEqual(item["thumb_url"], f"/gallery/{item['id']}/thumb")

    def test_the_preview_is_small_lossy_private_and_needs_sign_in(self):
        res = self.client.get("/gallery/1/preview")
        self.assertEqual((res.status_code, res.mimetype), (200, "image/jpeg"))
        shown = Image.open(io.BytesIO(res.data))
        self.assertLessEqual(max(shown.size), website.PREVIEW_SIDE)
        original = Image.open(GALLERY / "01-beach.png")
        self.assertLess(shown.width, original.width)                                  # never the full-size picture
        self.assertEqual(res.headers["Content-Disposition"], "inline")
        self.assertIn("no-store", res.headers["Cache-Control"])
        self.assertEqual(website.app.test_client().get("/gallery/1/preview").status_code, 401)
        self.assertEqual(website.app.test_client().get("/gallery/1/thumb").status_code, 401)

    def test_there_is_no_address_for_the_full_size_original(self):
        self.assertEqual(self.client.get("/gallery/1").status_code, 404)
        self.assertEqual(self.client.get("/gallery/1/full").status_code, 404)
        self.assertEqual(self.client.get("/gallery/999/preview").status_code, 404)

    def test_the_thumbnail_works_for_signed_in_users(self):
        res = self.client.get("/gallery/3/thumb")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Image.open(io.BytesIO(res.data)).format, "PNG")

    def test_the_browser_copy_endpoint_cannot_be_used_to_get_a_gallery_picture(self):
        res = self.client.post("/api/image/preview", data={"gallery": "1"}, content_type="multipart/form-data")
        self.assertEqual(res.status_code, 400)
        ok = self.client.post("/api/image/preview", data={"image": (io.BytesIO(noisy_png()), "x.png")}, content_type="multipart/form-data")
        self.assertEqual(ok.status_code, 200)                                         # uploads still get their preview

    def test_hiding_in_a_gallery_picture_still_works_from_the_server_side(self):
        res = self.hide(gallery="1")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(img.extract(res.data, password="pw-test-1"), b"a secret")

    def test_the_server_draws_the_changes_map_exactly(self):
        result = self.hide(gallery="1").data
        original = np.asarray(Image.open(GALLERY / "01-beach.png").convert("RGB"))
        changed = (original != np.asarray(Image.open(io.BytesIO(result)).convert("RGB"))).any(axis=2)
        res = self.client.post("/api/image/changes", data={"gallery": "1", "result": (io.BytesIO(result), "r.png")},
                               content_type="multipart/form-data").get_json()
        self.assertTrue(res["ok"], res)
        self.assertEqual((res["changed"], res["total"]), (int(changed.sum()), changed.size))
        self.assertGreater(res["changed"], 0)
        import base64
        map_ = np.asarray(Image.open(io.BytesIO(base64.b64decode(res["png"].split(",", 1)[1]))).convert("RGB"))
        self.assertEqual(map_.shape, original.shape)
        lit = (map_ == (94, 234, 212)).all(axis=2)
        self.assertTrue(np.array_equal(lit, changed))                                 # dot = 1: exactly the changed pixels
        wide = self.client.post("/api/image/changes", data={"gallery": "1", "dot": "3", "result": (io.BytesIO(result), "r.png")},
                                content_type="multipart/form-data").get_json()
        self.assertGreater(wide["changed"] and 1, 0)
        lit3 = (np.asarray(Image.open(io.BytesIO(base64.b64decode(wide["png"].split(",", 1)[1]))).convert("RGB")) == (94, 234, 212)).all(axis=2)
        self.assertGreater(lit3.sum(), lit.sum())                                     # wider dots stay visible when shown small

    def test_the_changes_map_refuses_pictures_that_are_not_results_of_that_gallery_picture(self):
        post = lambda data: self.client.post("/api/image/changes", data=data, content_type="multipart/form-data")  # noqa: E731
        stranger = Image.open(GALLERY / "01-beach.png").size
        rng = np.random.default_rng(5)
        buf = io.BytesIO()
        Image.fromarray(rng.integers(0, 256, (stranger[1], stranger[0], 3), dtype=np.uint8)).save(buf, "PNG")
        refused = post({"gallery": "1", "result": (io.BytesIO(buf.getvalue()), "r.png")}).get_json()
        self.assertFalse(refused["ok"])                                               # no use as an "equals the original?" oracle
        small = post({"gallery": "1", "result": (io.BytesIO(noisy_png(32, 32)), "r.png")}).get_json()
        self.assertEqual(small["code"], "size")
        self.assertFalse(post({"gallery": "u1", "result": (io.BytesIO(noisy_png()), "r.png")}).get_json()["ok"])
        self.assertEqual(website.app.test_client().post("/api/image/changes", data={}).status_code, 401)


class GeneratorOptionTests(Base):
    def test_the_capacity_numbers_are_the_real_ones(self):
        gallery_photo = (GALLERY / "01-beach.png").read_bytes()
        self.assertEqual(imagegen.capacities(960, 720)["png"], img.capacity(gallery_photo, "PNG", encrypted=True).max_message_bytes)
        self.assertEqual(imagegen.capacities(960, 720)["jpeg"],
                         img.capacity(gallery_photo, "JPEG", encrypted=True, max_side=img.MESSENGER_MAX_SIDE).max_message_bytes)

    def test_options_list_sizes_and_capacity_choices(self):
        body = self.client.get("/api/image/generate/options").get_json()
        self.assertTrue(body["ok"])
        self.assertGreaterEqual(len(body["sizes"]), 4)
        self.assertGreaterEqual(len(body["capacities"]), 4)
        caps = [s["png_capacity"] for s in body["sizes"]]
        self.assertTrue(all(c > 0 for c in caps) and len(set(caps)) > 1)
        self.assertEqual(website.app.test_client().get("/api/image/generate/options").status_code, 401)

    def test_a_capacity_choice_picks_the_smallest_size_that_fits(self):
        self.assertEqual(imagegen.smallest_size_for(1024), "small")
        self.assertEqual(imagegen.smallest_size_for(50 * 1024), "standard")
        self.assertEqual(imagegen.smallest_size_for(None), "hd")


class GenerateTests(Base):
    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(imagegen, "engine_order", return_value=[])       # offline: no network in tests
        patcher.start()
        self.addCleanup(patcher.stop)

    def generate(self, **fields):
        return self.client.post("/api/image/generate", data={"size": "small", **fields}, content_type="multipart/form-data")

    def test_a_random_picture_has_the_chosen_size_and_is_a_plain_rgb_png(self):
        res = self.generate(size="standard", capacity="paragraph")
        self.assertEqual((res.status_code, res.mimetype), (200, "image/png"))
        im = Image.open(io.BytesIO(res.data))
        self.assertEqual((im.size, im.mode, im.format), ((960, 720), "RGB", "PNG"))
        self.assertEqual(res.headers["X-Image-Engine"], "local")
        self.assertTrue(res.headers["X-Image-Prompt"])                                # a random prompt was chosen and reported
        self.assertEqual(res.headers["Cache-Control"], "no-store")

    def test_every_size_comes_out_exactly_as_listed(self):
        for sid, _, w, h in imagegen.SIZES:
            with self.subTest(size=sid):
                self.assertEqual(Image.open(io.BytesIO(self.generate(size=sid).data)).size, (w, h))

    def test_the_picture_really_holds_what_the_option_promised(self):
        res = self.generate(size="standard", capacity="document")
        promised = imagegen.capacities(960, 720)["png"]
        self.assertGreaterEqual(promised, 50 * 1024)
        self.assertEqual(img.capacity(res.data, "PNG", encrypted=True).max_message_bytes, promised)

    def test_a_generated_picture_hides_a_full_size_message_and_reveals_it(self):
        cover = self.generate(size="small", prompt="a calm blue ocean at dawn").data
        message = "".join(chr(97 + i % 26) for i in range(imagegen.capacities(640, 480)["png"]))
        hidden = self.client.post("/api/hide", data={"carrier": "image", "format": "PNG", "message": message, "password": "pw-test-1",
                                                     "image": (io.BytesIO(cover), "picture-ab12.png")}, content_type="multipart/form-data")
        self.assertEqual(hidden.status_code, 200)
        revealed = self.client.post("/api/reveal", data={"carrier": "image", "password": "pw-test-1", "image": (io.BytesIO(hidden.data), "p.png")},
                                    content_type="multipart/form-data").get_json()
        self.assertEqual(revealed["message"], message)

    def test_the_same_prompt_never_gives_the_same_picture(self):
        first, second = (self.generate(prompt="a red barn in a field").data for _ in range(2))
        self.assertNotEqual(first, second)           # a reproducible original could be compared with the finished picture

    def test_the_prompt_changes_the_colours_of_the_offline_picture(self):
        blue = np.asarray(Image.open(io.BytesIO(self.generate(prompt="deep blue ocean water").data))).reshape(-1, 3).mean(axis=0)
        green = np.asarray(Image.open(io.BytesIO(self.generate(prompt="green forest meadow").data))).reshape(-1, 3).mean(axis=0)
        self.assertGreater(blue[2], blue[1])
        self.assertGreater(green[1], green[2])

    def test_a_size_too_small_for_the_chosen_capacity_is_refused(self):
        res = self.generate(size="small", capacity="document")
        self.assertEqual(res.status_code, 400)
        self.assertIn("bigger size", res.get_json()["error"])
        self.assertEqual(self.generate(size="hd", capacity="max").status_code, 200)

    def test_unknown_choices_are_refused(self):
        self.assertEqual(self.generate(size="gigantic").status_code, 400)
        self.assertEqual(self.generate(size="small", capacity="everything").status_code, 400)
        self.assertEqual(self.client.post("/api/image/generate", data={}).status_code, 400)
        self.assertEqual(website.app.test_client().post("/api/image/generate", data={"size": "small"}).status_code, 401)

    def test_nothing_is_stored_on_the_server(self):
        data = Path(website.db.DATA)
        before = sorted(str(p) for p in data.rglob("*") if p.is_file() and p.suffix != ".db" and "journal" not in p.name)
        self.generate(prompt="anything")
        after = sorted(str(p) for p in data.rglob("*") if p.is_file() and p.suffix != ".db" and "journal" not in p.name)
        self.assertEqual(before, after)

    def test_prompts_are_cleaned_and_limited(self):
        self.assertEqual(imagegen.clean_prompt("  a\x00 b\n\n c\t"), "a b c")
        self.assertEqual(len(imagegen.clean_prompt("x" * 5000)), imagegen.MAX_PROMPT)
        self.assertTrue(imagegen.random_prompt())

    def test_too_many_pictures_in_a_short_time_are_refused(self):
        for _ in range(website.GENERATE_LIMIT):
            self.assertEqual(self.generate().status_code, 200)
        res = self.generate()
        self.assertEqual((res.status_code, res.get_json()["code"]), (429, "slow_down"))


class AiServiceTests(Base):
    """The AI engines, with the network replaced by stand-ins."""

    def generate(self, **fields):
        return self.client.post("/api/image/generate", data={"size": "small", "prompt": "a harbour", **fields}, content_type="multipart/form-data")

    def test_an_ai_picture_is_resized_to_the_exact_size_and_the_prompt_is_passed_on(self):
        service = mock.Mock(return_value=noisy_png(512, 384, 9))
        with mock.patch.object(imagegen, "engine_order", return_value=["pollinations"]), mock.patch.object(imagegen, "_pollinations", service):
            res = self.generate(size="standard")
        self.assertEqual(res.headers["X-Image-Engine"], "pollinations")
        self.assertEqual(Image.open(io.BytesIO(res.data)).size, (960, 720))
        self.assertEqual(service.call_args.args[:3], ("a harbour", 960, 720))
        self.assertEqual(res.headers["X-Image-Note"], "")

    def test_if_the_ai_service_fails_a_local_picture_is_made_and_the_user_is_told(self):
        broken = mock.Mock(side_effect=imagegen.GenError("down"))
        with mock.patch.object(imagegen, "engine_order", return_value=["pollinations"]), mock.patch.object(imagegen, "_pollinations", broken):
            res = self.generate()
        self.assertEqual((res.status_code, res.headers["X-Image-Engine"]), (200, "local"))
        from urllib.parse import unquote
        self.assertIn("could not be reached", unquote(res.headers["X-Image-Note"]))

    def test_if_the_ai_service_says_wait_the_user_is_asked_to_wait_instead_of_getting_noise(self):
        busy = mock.Mock(side_effect=imagegen.Busy(34))
        with mock.patch.object(imagegen, "engine_order", return_value=["pollinations"]), mock.patch.object(imagegen, "_pollinations", busy):
            res = self.generate()
        self.assertEqual(res.status_code, 429)
        self.assertEqual(res.get_json()["error"], "The AI is busy. Try again in about 34 seconds.")

    def test_the_free_limit_answer_becomes_a_wait_with_its_seconds(self):
        import urllib.error
        body = io.BytesIO(b'{"error":{"code":"FREE_LIMIT","message":"Free limit reached: 1 image every 45 seconds per IP. Retry after 34s"}}')
        limit = urllib.error.HTTPError("https://image.pollinations.ai/x", 402, "Payment Required", {}, body)
        with mock.patch.object(imagegen.urllib.request, "urlopen", side_effect=limit):
            with self.assertRaises(imagegen.Busy) as caught:
                imagegen._pollinations("a harbour", 960, 720)
        self.assertEqual(caught.exception.seconds, 34)

    def test_something_that_is_not_a_picture_is_never_passed_on(self):
        with mock.patch.object(imagegen, "engine_order", return_value=["pollinations"]), \
                mock.patch.object(imagegen, "_pollinations", return_value=b"<html>not an image</html>"):
            res = self.generate()
        self.assertEqual(res.headers["X-Image-Engine"], "local")
        self.assertEqual(Image.open(io.BytesIO(res.data)).size, (640, 480))

    def test_the_first_engine_that_works_is_used_and_the_next_is_not_called(self):
        first, second = mock.Mock(return_value=noisy_png(64, 64)), mock.Mock(return_value=noisy_png(64, 64))
        with mock.patch.object(imagegen, "engine_order", return_value=["openai", "pollinations"]), \
                mock.patch.object(imagegen, "_openai", first), mock.patch.object(imagegen, "_pollinations", second), \
                mock.patch.object(imagegen, "config", return_value={"ENGINE": "auto", "OPENAI_API_KEY": "k", "POLLINATIONS_TOKEN": ""}):
            res = self.generate()
        self.assertEqual(res.headers["X-Image-Engine"], "openai")
        second.assert_not_called()

    def test_engine_settings(self):
        base = {"ENGINE": "auto", "OPENAI_API_KEY": "", "POLLINATIONS_TOKEN": ""}
        self.assertEqual(imagegen.engine_order(base), ["pollinations"])
        self.assertEqual(imagegen.engine_order({**base, "OPENAI_API_KEY": "k"}), ["openai", "pollinations"])
        self.assertEqual(imagegen.engine_order({**base, "ENGINE": "local"}), [])
        self.assertEqual(imagegen.engine_order({**base, "ENGINE": "openai"}), [])      # asked for OpenAI but no key
        self.assertEqual(imagegen.engine_order({**base, "ENGINE": "openai", "OPENAI_API_KEY": "k"}), ["openai"])

    def test_the_options_tell_the_user_whether_the_prompt_leaves_the_server(self):
        with mock.patch.object(imagegen, "engine_order", return_value=["pollinations"]):
            self.assertTrue(self.client.get("/api/image/generate/options").get_json()["sends_prompt"])
        with mock.patch.object(imagegen, "engine_order", return_value=[]):
            body = self.client.get("/api/image/generate/options").get_json()
        self.assertFalse(body["sends_prompt"])
        self.assertEqual(body["engine"], "local")


if __name__ == "__main__":
    unittest.main()
