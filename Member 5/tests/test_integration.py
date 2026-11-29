"""Integration tests: the two algorithms together, and through the website.

The first part checks that the image and text modules can be combined. The
second part drives Member 3's Flask application the way the browser does
(register, hide and download, upload and reveal), using Flask's built-in test
client. The website's data folder is replaced by a temporary folder, so running
the tests never touches real accounts.

Run from the "Member 5" folder:
    python -m unittest discover -s tests -v
"""
from __future__ import annotations

import base64
import io
import itertools
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import common  # noqa: E402
from common import image_stego, text_stego, to_bytes  # noqa: E402


class AlgorithmsTogetherTests(unittest.TestCase):
    def setUp(self):
        self.cover = to_bytes(common.gradient_image())

    def test_stego_text_can_be_hidden_inside_an_image(self):
        # Two layers: a secret inside a sentence, and that sentence inside a picture.
        inner = text_stego.hide("Nothing special in this sentence.", "inner secret", "text pass")
        picture = image_stego.embed(self.cover, inner, password="image pass")
        recovered = image_stego.extract(picture.image, password="image pass").decode("utf-8")
        self.assertEqual(recovered, inner)
        self.assertEqual(text_stego.reveal(recovered, "text pass"), "inner secret")

    def test_same_secret_survives_both_carriers(self):
        for secret in ("plain ascii", "مرحبا 🔐 émoji", "x" * 1000):
            with self.subTest(secret=secret[:12]):
                from_image = image_stego.extract(image_stego.embed(self.cover, secret).image).decode("utf-8")
                from_text = text_stego.reveal(text_stego.hide("A normal sentence.", secret))
                self.assertEqual(from_image, secret)
                self.assertEqual(from_text, secret)

    def test_a_message_from_one_carrier_is_not_accepted_by_the_other(self):
        text = text_stego.hide("A normal sentence.", "secret")
        with self.assertRaises(image_stego.StegoError):
            image_stego.extract(text.encode("utf-8"))
        with self.assertRaises(text_stego.TextStegoError):
            text_stego.reveal(self.cover.decode("latin-1"))

    def test_both_modules_report_errors_the_same_way(self):
        # The website turns ValueError subclasses into messages for the user.
        self.assertTrue(issubclass(image_stego.StegoError, ValueError))
        self.assertTrue(issubclass(text_stego.TextStegoError, ValueError))
        self.assertTrue(issubclass(image_stego.PasswordError, image_stego.StegoError))
        self.assertTrue(issubclass(text_stego.TextPasswordError, text_stego.TextStegoError))


class WebsiteTests(unittest.TestCase):
    """End-to-end tests of Member 3's website (Stego Studio): hide, download, upload, reveal."""

    @classmethod
    def setUpClass(cls):
        try:
            import flask  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("Flask is not installed")
        if not (common.MEMBER3 / "app.py").exists():
            raise unittest.SkipTest("Member 3's website is not in the repository")

        # Point the website at an empty temporary data folder before it starts.
        cls.folder = tempfile.TemporaryDirectory()
        os.environ["STEGO_VERIFY_EMAIL"] = "0"
        import db
        db.DATA = Path(cls.folder.name) / "data"
        db.DB = db.DATA / "stego.db"
        import app as website
        website.app.config["TESTING"] = True
        cls.website = website

        cls.alice = cls.new_user("alice@example.com", "Alice")
        cls.bob = cls.new_user("bob@example.com", "Bob")

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    @classmethod
    def new_user(cls, email: str, name: str):
        client = cls.website.app.test_client()
        response = client.post("/api/auth/register", json={
            "handle": email, "first_name": name, "last_name": "Tester", "password": "test-password"})
        assert response.status_code == 200, response.get_json()
        return client

    def setUp(self):
        self.website.attempts.clear()      # every test starts with no wrong-password count

    def hide(self, client, **fields):
        fields.setdefault("password", "pw-test-1")      # needed (6+ characters) unless lock="0" is sent
        return client.post("/api/hide", data=fields, content_type="multipart/form-data")

    def reveal(self, client, **fields):
        fields.setdefault("password", "pw-test-1")
        return client.post("/api/reveal", data=fields, content_type="multipart/form-data")

    def hide_picture(self, client, **fields) -> bytes:
        """Hide in a picture and return the downloaded file."""
        response = self.hide(client, carrier="image", **fields)
        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.data
        response.close()
        return data

    def reveal_picture(self, client, picture: bytes, password="pw-test-1"):
        return self.reveal(client, carrier="image", image=(io.BytesIO(picture), "stego.png"), password=password)

    # ------------------------------------------------------------ text carrier

    def test_text_hidden_by_alice_is_revealed_by_bob(self):
        hidden = self.hide(self.alice, carrier="text", cover="See you at lunch tomorrow.", message="the code is 4551")
        self.assertEqual(hidden.status_code, 200, hidden.get_json())
        stego = hidden.get_json()["text"]
        self.assertEqual(text_stego.strip_hidden(stego), "See you at lunch tomorrow.")
        revealed = self.reveal(self.bob, carrier="text", text=stego)
        self.assertEqual(revealed.get_json()["message"], "the code is 4551")

    def test_locked_text_needs_the_password(self):
        stego = self.hide(self.alice, carrier="text", cover="See you at lunch tomorrow.",
                          message="locked secret", password="open sesame").get_json()["text"]
        for wrong in ("", "wrong password"):
            refused = self.reveal(self.bob, carrier="text", text=stego, password=wrong)
            self.assertEqual(refused.status_code, 401)
            self.assertEqual(refused.get_json()["code"], "password")
        opened = self.reveal(self.bob, carrier="text", text=stego, password="open sesame")
        self.assertEqual(opened.get_json()["message"], "locked secret")

    def test_lock_switched_off_needs_no_password(self):
        # Text: hidden with lock="0", revealed with no password at all (any typed password is ignored).
        hidden = self.hide(self.alice, carrier="text", cover="Meet me at noon.", message="open note", lock="0", password="")
        self.assertEqual(hidden.status_code, 200, hidden.get_json())
        stego = hidden.get_json()["text"]
        for typed in ("", "anything-1"):
            self.assertEqual(self.reveal(self.bob, carrier="text", text=stego, password=typed).get_json()["message"], "open note")
        # Picture: the same, and the file really is unlocked for the algorithm too.
        upload = (io.BytesIO(to_bytes(common.noise_image())), "cover.png")
        picture = self.hide_picture(self.alice, image=upload, format="PNG", message="open picture", lock="0", password="")
        self.assertEqual(image_stego.extract(picture), b"open picture")
        self.assertEqual(self.reveal_picture(self.bob, picture, "").get_json()["message"], "open picture")

    def test_missing_password_on_a_locked_message_is_not_a_wrong_guess(self):
        # Asking without a password only gets "needs its password"; it must not use up the 5 wrong tries.
        stego = self.hide(self.alice, carrier="text", cover="Locked one.", message="x", password="right-pass").get_json()["text"]
        for _ in range(6):
            refused = self.reveal(self.bob, carrier="text", text=stego, password="")
            self.assertEqual((refused.status_code, refused.get_json()["code"]), (401, "password"))
        self.assertEqual(self.reveal(self.bob, carrier="text", text=stego, password="right-pass").status_code, 200)

    # ----------------------------------------------------------- image carrier

    def test_picture_from_the_gallery_downloads_and_reveals(self):
        if not common.gallery_covers():
            self.skipTest("Member 3's gallery pictures are not in the repository")
        response = self.hide(self.alice, carrier="image", gallery="1", format="PNG", message="hidden in the ocean")
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.mimetype, "image/png")
        self.assertIn("attachment", response.headers["Content-Disposition"])
        picture = response.data
        response.close()
        # The downloaded file is a real stego image that the algorithm can read on its own...
        self.assertEqual(image_stego.extract(picture, password="pw-test-1"), b"hidden in the ocean")
        # ...and uploading it to Reveal gives the message back.
        revealed = self.reveal_picture(self.bob, picture)
        self.assertEqual(revealed.get_json()["message"], "hidden in the ocean")

    def test_uploaded_picture_with_password(self):
        for output_format in ("PNG", "BMP"):
            with self.subTest(output_format=output_format):
                upload = (io.BytesIO(to_bytes(common.noise_image())), "cover.png")
                picture = self.hide_picture(self.alice, image=upload, format=output_format,
                                            message="مرحبا 🔐", password="open sesame")
                self.assertEqual(self.reveal_picture(self.bob, picture, "wrong").status_code, 401)
                opened = self.reveal_picture(self.bob, picture, "open sesame").get_json()
                self.assertEqual((opened["message"], opened["format"]), ("مرحبا 🔐", output_format))

    def test_capacity_shown_by_the_website_matches_the_algorithm(self):
        cover = to_bytes(common.noise_image())
        for encrypted in ("0", "1"):
            with self.subTest(encrypted=encrypted):
                answer = self.alice.post("/api/image/capacity", content_type="multipart/form-data", data={
                    "image": (io.BytesIO(cover), "cover.png"), "format": "PNG", "encrypted": encrypted}).get_json()
                expected = image_stego.capacity(cover, "PNG", encrypted=encrypted == "1")
                self.assertEqual(answer["max_message_bytes"], expected.max_message_bytes)
                self.assertTrue(answer["can_embed"])

    # ------------------------------------------------------------------ errors

    def test_message_too_long_for_the_picture(self):
        upload = (io.BytesIO(to_bytes(common.noise_image(48, 48))), "small.png")
        response = self.hide(self.alice, carrier="image", image=upload, format="PNG", message="x" * 5000)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.get_json()["ok"])

    def test_file_that_is_not_a_picture(self):
        upload = (io.BytesIO(b"this is not an image"), "notes.txt")
        self.assertEqual(self.hide(self.alice, carrier="image", image=upload, format="PNG", message="x").status_code, 400)
        notes = (io.BytesIO(b"this is not an image"), "notes.txt")
        self.assertEqual(self.reveal(self.alice, carrier="image", image=notes).status_code, 400)

    def test_missing_parts_of_the_form(self):
        cases = {
            "hide: no password": ("hide", dict(carrier="text", cover="A cover sentence.", message="secret", password="")),
            "hide: password under 6 characters": ("hide", dict(carrier="text", cover="A cover sentence.", message="secret", password="abc")),
            "hide: no secret message": ("hide", dict(carrier="text", cover="A cover sentence.", message="")),
            "hide: no cover text": ("hide", dict(carrier="text", cover="", message="secret")),
            "hide: no picture": ("hide", dict(carrier="image", format="PNG", message="secret")),
            "reveal: no picture": ("reveal", dict(carrier="image")),
            "reveal: no text": ("reveal", dict(carrier="text", text="")),
        }
        for name, (action, fields) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(getattr(self, action)(self.alice, **fields).status_code, 400)

    def test_ordinary_picture_has_no_message(self):
        response = self.reveal_picture(self.bob, to_bytes(common.noise_image()))
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.get_json()["ok"])

    def test_wrong_passwords_are_limited(self):
        # After 5 wrong passwords the account must wait, even for the right one; a wrong sign-in is limited the same way.
        stego = self.hide(self.alice, carrier="text", cover="Guess the password.", message="x",
                          password="right-pass").get_json()["text"]
        for attempt in range(5):
            self.assertEqual(self.reveal(self.bob, carrier="text", text=stego, password=f"guess-{attempt}").status_code, 401)
        blocked = self.reveal(self.bob, carrier="text", text=stego, password="right-pass")
        self.assertEqual((blocked.status_code, blocked.get_json()["code"]), (429, "slow_down"))
        self.assertEqual(self.reveal(self.alice, carrier="text", text=stego, password="right-pass").status_code, 200)

        visitor = self.website.app.test_client()
        for attempt in range(5):
            wrong = visitor.post("/api/auth/login", json={"handle": "alice@example.com", "password": f"guess-{attempt}"})
            self.assertEqual(wrong.status_code, 401)
        self.assertEqual(visitor.post("/api/auth/login", json={"handle": "alice@example.com",
                                                               "password": "test-password"}).status_code, 429)

    def test_unexpected_server_error_is_a_clear_message(self):
        # A text that cannot be hidden used to crash with an HTML error page (issue 1); now it is a JSON error.
        response = self.hide(self.alice, carrier="text", cover="​ ​", message="x")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.get_json()["ok"])

    def test_visitors_who_are_not_signed_in_are_refused(self):
        visitor = self.website.app.test_client()
        self.assertEqual(self.hide(visitor, carrier="text", cover="A cover.", message="x").status_code, 401)
        self.assertEqual(self.reveal(visitor, carrier="text", text="A cover.").status_code, 401)

    def test_nothing_hidden_is_stored_by_the_website(self):
        secret = "this exact sentence must not be stored"
        stego = self.hide(self.alice, carrier="text", cover="A harmless sentence.",
                          message=secret, password="open sesame").get_json()["text"]
        self.reveal(self.bob, carrier="text", text=stego, password="open sesame")
        import db
        stored = db.DB.read_bytes()
        self.assertNotIn(secret.encode("utf-8"), stored)
        self.assertNotIn(stego.encode("utf-8"), stored)

    # ------------------------------------- new features: self-destruct, split, spread, QR

    def picture_upload(self, seed=1, size=(64, 64), name="cover.png"):
        return (io.BytesIO(to_bytes(common.noise_image(*size, seed=seed))), name)

    @staticmethod
    def parts_of(response) -> list[bytes]:
        """The pictures of a split or spread hide, decoded from their data URIs."""
        body = response.get_json()
        return [base64.b64decode(part["data"].split(",", 1)[1]) for part in body["parts"]]

    def reveal_pictures(self, client, pictures: list[bytes], password="pw-test-1"):
        """Reveal with the first picture in "image" and the others as extra pictures, in this order."""
        fields = {"carrier": "image", "password": password, "image": (io.BytesIO(pictures[0]), "p1.png")}
        if len(pictures) > 1:
            fields["more"] = [(io.BytesIO(p), f"p{i}.png") for i, p in enumerate(pictures[1:], 2)]
        return client.post("/api/reveal", data=fields, content_type="multipart/form-data")

    def later(self, minutes: int):
        """Pretend the website's clock is this many minutes in the future."""
        return mock.patch.object(self.website, "_now", return_value=self.website._now() + timedelta(minutes=minutes))

    def test_self_destruct_reveals_before_the_date_and_refuses_after_it(self):
        # One hour: readable now, refused two hours later with code "expired".
        stego = self.hide(self.alice, carrier="text", cover="See you at lunch.", message="gone soon",
                          expires="60").get_json()
        self.assertIsNotNone(stego["expires"])
        opened = self.reveal(self.bob, carrier="text", text=stego["text"]).get_json()
        self.assertEqual((opened["message"], opened["expires"]), ("gone soon", stego["expires"]))
        # The clock is set to the exact minute before and the exact minute of the date (naive UTC, like app._now).
        expires_at = datetime.strptime(stego["expires"], "%Y-%m-%dT%H:%M:%SZ")
        with mock.patch.object(self.website, "_now", return_value=expires_at - timedelta(minutes=1)):
            self.assertEqual(self.reveal(self.bob, carrier="text", text=stego["text"]).status_code, 200)
        with mock.patch.object(self.website, "_now", return_value=expires_at):
            refused = self.reveal(self.bob, carrier="text", text=stego["text"])
            self.assertEqual((refused.status_code, refused.get_json().get("code")), (410, "expired"))
            self.assertNotIn("gone soon", str(refused.get_json()))
        # The same with a picture: the date travels inside the hidden message.
        response = self.hide(self.alice, carrier="image", image=self.picture_upload(), format="PNG",
                             message="picture gone soon", expires="1440")
        self.assertTrue(response.headers.get("X-Stego-Expires"))
        picture = response.data
        response.close()
        self.assertEqual(self.reveal_picture(self.bob, picture).get_json()["message"], "picture gone soon")
        with self.later(2 * 1440):
            self.assertEqual(self.reveal_picture(self.bob, picture).get_json().get("code"), "expired")

    def test_an_expired_picture_can_still_be_read_without_the_website(self):
        # A known limit (README, security notes): the date is checked by the website, not by the encryption.
        # Anyone with the picture, the password and Member 1's code reads the message after the date.
        import extras
        response = self.hide(self.alice, carrier="image", image=self.picture_upload(), format="PNG",
                             message="still readable", expires="60")
        picture = response.data
        response.close()
        with self.later(2 * 60):
            self.assertEqual(self.reveal_picture(self.bob, picture).get_json().get("code"), "expired")
        message, when = extras.unwrap_expiry(image_stego.extract(picture, password="pw-test-1").decode("utf-8"))
        self.assertEqual(message, "still readable")
        self.assertIsNotNone(when)                                   # the date is there, but nothing enforces it
        with self.assertRaises(image_stego.PasswordError):          # without the password it stays unreadable
            image_stego.extract(picture)

    def test_self_destruct_needs_the_lock_and_a_listed_time(self):
        no_lock = self.hide(self.alice, carrier="text", cover="A cover.", message="x", lock="0", password="", expires="60")
        self.assertEqual(no_lock.status_code, 400)
        self.assertIn("password lock", no_lock.get_json()["error"])
        for minutes in ("5", "-60", "soon"):
            with self.subTest(expires=minutes):
                self.assertEqual(self.hide(self.alice, carrier="text", cover="A cover.", message="x",
                                           expires=minutes).status_code, 400)

    def test_split_gives_two_different_pictures_that_reveal_in_either_order(self):
        response = self.hide(self.alice, carrier="image", format="PNG", message="only both halves together",
                             split="1", image=self.picture_upload(1), image2=self.picture_upload(2, name="other.png"),
                             expires="1440")
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertTrue(response.get_json()["split"])
        expires = response.get_json()["expires"]
        first, second = self.parts_of(response)
        self.assertNotEqual(first, second)
        for order in ([first, second], [second, first]):
            with self.subTest(part_1_first=order[0] == first):
                opened = self.reveal_pictures(self.bob, order).get_json()
                self.assertEqual((opened["message"], opened["expires"]), ("only both halves together", expires))
        # One half alone is not enough, and the algorithm alone finds only random-looking bytes in it.
        for half in (first, second):
            alone = self.reveal_picture(self.bob, half)
            self.assertEqual((alone.status_code, alone.get_json().get("code")), (400, "need_part"))
            self.assertNotIn(b"only both halves", image_stego.extract(half, password="pw-test-1"))
        # Halves of two different messages are refused.
        other = self.hide(self.alice, carrier="image", format="PNG", message="a different message!!",
                          split="1", image=self.picture_upload(3), image2=self.picture_upload(4))
        mixed = self.reveal_pictures(self.bob, [first, self.parts_of(other)[1]])
        self.assertEqual((mixed.status_code, mixed.get_json().get("code")), (400, "need_part"))
        self.assertIn("different messages", mixed.get_json()["error"])

    def test_message_spread_over_three_pictures_reveals_in_every_order(self):
        secret = "".join(chr(65 + i % 26) for i in range(600))      # too long for one 64 x 64 picture
        response = self.hide(self.alice, carrier="image", format="PNG", message=secret, more_count="2",
                             image=self.picture_upload(1), image_m0=self.picture_upload(2), image_m1=self.picture_upload(3))
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertTrue(response.get_json()["chain"])
        pieces = self.parts_of(response)
        self.assertEqual(len(pieces), 3)
        for order in itertools.permutations(pieces):
            with self.subTest(order=[pieces.index(p) + 1 for p in order]):
                self.assertEqual(self.reveal_pictures(self.bob, list(order)).get_json()["message"], secret)
        missing = self.reveal_pictures(self.bob, [pieces[0], pieces[2]])
        self.assertEqual((missing.status_code, missing.get_json().get("code")), (400, "need_part"))
        self.assertIn("Add picture 2 of 3", missing.get_json()["error"])

    def test_short_message_with_extra_pictures_is_one_normal_picture(self):
        response = self.hide(self.alice, carrier="image", format="PNG", message="short enough", more_count="2",
                             image=self.picture_upload(1), image_m0=self.picture_upload(2), image_m1=self.picture_upload(3))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/png")      # a file download, not a list of pictures
        picture = response.data
        response.close()
        self.assertEqual(self.reveal_picture(self.bob, picture).get_json()["message"], "short enough")

    def test_message_too_long_even_for_all_the_pictures(self):
        response = self.hide(self.alice, carrier="image", format="PNG", message="x" * 2000, more_count="1",
                             image=self.picture_upload(1), image_m0=self.picture_upload(2))
        self.assertEqual(response.status_code, 400)
        self.assertIn("Add another picture", response.get_json()["error"])

    def test_an_ordinary_picture_among_the_added_ones_is_named(self):
        stego = self.hide_picture(self.alice, image=self.picture_upload(1), format="PNG", message="real one")
        ordinary = to_bytes(common.noise_image(64, 64, seed=9))
        refused = self.reveal_pictures(self.bob, [stego, ordinary])
        self.assertEqual((refused.status_code, refused.get_json().get("code")), (400, "need_part"))
        self.assertIn("Picture 2 has no hidden message", refused.get_json()["error"])

    @unittest.expectedFailure
    def test_two_separate_messages_given_together_are_refused(self):
        # Issue 8 (Member 3's extras.combine): two ordinary stego pictures of two different hides, given to
        # Reveal together, return the first message and silently drop the second one.
        one = self.hide_picture(self.alice, image=self.picture_upload(1), format="PNG", message="message one")
        two = self.hide_picture(self.alice, image=self.picture_upload(2), format="PNG", message="message two")
        refused = self.reveal_pictures(self.bob, [one, two])
        self.assertEqual((refused.status_code, refused.get_json().get("code")), (400, "need_part"))

    def test_qr_code_of_a_stego_text(self):
        try:
            import segno  # noqa: F401
        except ImportError:
            self.skipTest("segno is not installed (pip install -r requirements.txt)")
        stego = self.hide(self.alice, carrier="text", cover="Scan me.", message="via QR").get_json()["text"]
        answer = self.alice.post("/api/qr", json={"text": stego}).get_json()
        self.assertTrue(answer["ok"])
        prefix, data = answer["png"].split(",", 1)
        self.assertEqual(prefix, "data:image/png;base64")
        self.assertTrue(base64.b64decode(data).startswith(b"\x89PNG"))
        too_long = self.alice.post("/api/qr", json={"text": "x" * 5000})
        self.assertEqual(too_long.status_code, 400)
        self.assertIn("too long for a QR code", too_long.get_json()["error"])
        self.assertEqual(self.alice.post("/api/qr", json={"text": ""}).status_code, 400)
        self.assertEqual(self.website.app.test_client().post("/api/qr", json={"text": stego}).status_code, 401)

    # ------------------------------------------- Member 4: History and Learn tabs

    def history(self, client) -> list[dict]:
        response = client.get("/api/history")
        self.assertEqual(response.status_code, 200, response.get_json())
        return response.get_json()["items"]

    def test_history_records_hide_and_reveal_without_the_secret(self):
        if not (common.MEMBER4 / "member4.py").exists():
            self.skipTest("Member 4's folder is not in the repository")
        hider = self.new_user("hist.hider@example.com", "Hana")
        revealer = self.new_user("hist.revealer@example.com", "Rami")
        secret = "history must only keep the length"
        stego = self.hide(hider, carrier="text", cover="Nothing unusual here.",
                          message=secret, password="pw-123").get_json()["text"]
        self.assertEqual(self.reveal(revealer, carrier="text", text=stego, password="wrong").status_code, 401)
        self.assertEqual(self.reveal(revealer, carrier="text", text=stego, password="pw-123").status_code, 200)
        upload = (io.BytesIO(to_bytes(common.noise_image())), "cover.png")
        self.hide_picture(hider, image=upload, format="PNG", message="in a picture")

        hides = self.history(hider)
        reveals = self.history(revealer)
        self.assertEqual([row["action"] for row in hides], ["hide", "hide"])
        self.assertEqual([row["carrier"] for row in hides], ["image", "text"])
        self.assertTrue(all(row["success"] for row in hides))
        self.assertEqual([row["action"] for row in reveals], ["reveal", "reveal"])
        self.assertEqual(hides[1]["message_chars"], len(secret))
        self.assertTrue(hides[1]["locked"])
        self.assertEqual(sorted(row["success"] for row in reveals), [False, True])
        self.assertNotIn(secret, str(hides + reveals))

        csv_file = revealer.get("/api/history.csv")
        self.assertEqual(csv_file.status_code, 200)
        self.assertNotIn(secret, csv_file.get_data(as_text=True))
        csv_file.close()

    def test_history_is_private_to_each_user(self):
        if not (common.MEMBER4 / "member4.py").exists():
            self.skipTest("Member 4's folder is not in the repository")
        writer = self.new_user("hist.writer@example.com", "Wafa")
        outsider = self.new_user("hist.outsider@example.com", "Omar")
        self.hide(writer, carrier="text", cover="A private note.", message="x")
        self.assertEqual(len(self.history(writer)), 1)
        self.assertEqual(self.history(outsider), [])
        self.assertEqual(self.website.app.test_client().get("/api/history").status_code, 401)

    def test_learn_walkthrough_uses_the_real_algorithms(self):
        if not (common.MEMBER4 / "member4.py").exists():
            self.skipTest("Member 4's folder is not in the repository")
        text = self.alice.post("/api/learn/text", data={"cover": "See you at lunch tomorrow.", "message": "learn"})
        self.assertEqual(text.status_code, 200, text.get_json())
        self.assertTrue(text.get_json()["ok"])
        upload = (io.BytesIO(to_bytes(common.gradient_image(96, 96))), "cover.png")
        image = self.alice.post("/api/learn/image", content_type="multipart/form-data",
                                data={"image": upload, "message": "learn"})
        self.assertEqual(image.status_code, 200, image.get_json())
        self.assertTrue(image.get_json()["ok"])
        self.assertEqual(self.alice.post("/api/learn/text", data={"cover": "", "message": "x"}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
