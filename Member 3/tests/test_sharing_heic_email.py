"""End-to-end tests for the things that used to fail for real users.

1. A picture hidden on the website, sent as a WhatsApp photo (re-compressed, big photos shrunk), downloaded by the
   receiver and revealed again while signed in as the receiver.
2. PNG messages sent as a WhatsApp *photo* are lost; the website must say why (and PNG sent as a file must work).
3. iPhone HEIC (and phone "MPO" JPEG) pictures as covers, with a browser-viewable preview.
4. E-mail codes: sign-up -> code by e-mail -> verify -> sign in, against a mock sender AND a real SMTP conversation
   with a local test mail server (STARTTLS + login), plus the settings reader.

Run from the 'Member 3' folder:   python -m unittest discover -s tests -v
Uses a temporary database; never touches real accounts.
"""
import io
import os
import re
import ssl
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if "app" not in sys.modules:
    _TMP = tempfile.TemporaryDirectory(prefix="stego-sharing-test-")
    os.environ["STEGO_DATA_DIR"] = _TMP.name
    os.environ["STEGO_VERIFY_EMAIL"] = "0"
import app as website  # noqa: E402
import mailer  # noqa: E402

HEIC = ROOT.parent / "Member 1" / "support" / "tests" / "fixtures" / "synthetic.heic"
PASSWORD = "ExamplePassword123!"


def photo(w, h, seed=0):
    """A photo-like picture: smooth colour fields, hard-edged shapes and a little noise."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    out = np.zeros((h, w, 3), np.float32)
    for c in range(3):
        f = np.zeros((h, w), np.float32)
        for _ in range(10):
            fx, fy = rng.uniform(0.002, 0.05, 2)
            ph = rng.uniform(0, 6.28, 2)
            f += rng.uniform(10, 40) * np.sin(x * fx * 6.28 + ph[0]) * np.cos(y * fy * 6.28 + ph[1])
        out[:, :, c] = 128 + f
    for _ in range(6):
        x0, y0 = int(rng.integers(0, w - 60)), int(rng.integers(0, h - 60))
        out[y0:y0 + int(rng.integers(20, h // 3)), x0:x0 + int(rng.integers(20, w // 3))] += rng.uniform(-60, 60, 3)
    out += rng.normal(0, 4, out.shape)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def encode(im, fmt="PNG", **kw):
    b = io.BytesIO()
    im.save(b, fmt, **kw)
    return b.getvalue()


def whatsapp(data, quality=65, limit=1600):
    """What WhatsApp does to a photo: decode, shrink if the long side is over ~1600 px, re-compress as 4:2:0 JPEG."""
    im = Image.open(io.BytesIO(data)).convert("RGB")
    if max(im.size) > limit:
        k = limit / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.BICUBIC)
    return encode(im, "JPEG", quality=quality, subsampling=2, optimize=True)


def register(client, email, first):
    r = client.post("/api/auth/register", json={"handle": email, "first_name": first, "last_name": "Test", "password": PASSWORD})
    assert r.status_code == 200 and r.json["ok"], r.json


def upload(data, name):
    return (io.BytesIO(data), name)


class WhatsAppScenarioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        website.app.config.update(TESTING=True)
        cls.alice, cls.bob, cls.eve = (website.app.test_client() for _ in range(3))
        for client, first, email in ((cls.alice, "Alice", "wa-alice@example.com"), (cls.bob, "Bob", "wa-bob@example.com"),
                                     (cls.eve, "Eve", "wa-eve@example.com")):
            register(client, email, first)
        cls.big = encode(photo(3000, 2000, seed=11))        # a phone-sized photo

    def hide(self, client, data=None, gallery=None, fmt="JPEG", **extra):
        form = {"carrier": "image", "message": extra.pop("message", "Meet me at five"), "format": fmt, **extra}
        if gallery:
            form["gallery"] = gallery
        else:
            form["image"] = upload(data, "cover.png")
        return client.post("/api/hide", data=form, content_type="multipart/form-data")

    def reveal(self, client, picture, **extra):
        return client.post("/api/reveal", data={"carrier": "image", "image": upload(picture, "received.jpg"), **extra},
                           content_type="multipart/form-data")

    def test_automatic_delivery_survives_whatsapp_photo(self):
        # The exact scenario: hide (automatic, for Bob) -> download -> send as a WhatsApp photo -> Bob signs in and reveals.
        res = self.hide(self.alice, self.big, automatic="1", lock="1", recipient="wa-bob@example.com", external_only="1")
        self.assertEqual(res.status_code, 200, res.get_json(silent=True))
        self.assertEqual(res.mimetype, "image/jpeg")
        self.assertEqual(max(Image.open(io.BytesIO(res.data)).size), 1024)       # shrunk so WhatsApp has nothing to resize
        received = whatsapp(res.data, quality=65)
        got = self.reveal(self.bob, received)
        self.assertEqual(got.status_code, 200, got.get_json())
        self.assertEqual(got.json["message"], "Meet me at five")
        self.assertTrue(got.json["automatic"])
        # nobody else can open it, not even the sender
        for other in (self.eve, self.alice):
            denied = self.reveal(other, received)
            self.assertNotEqual(denied.status_code, 200)
            self.assertNotIn("Meet me at five", denied.get_data(as_text=True))

    def test_every_gallery_picture_works_on_whatsapp(self):
        for gid in range(1, 11):
            with self.subTest(gallery=gid):
                res = self.hide(self.alice, gallery=str(gid), automatic="1", lock="1", recipient="wa-bob@example.com", external_only="1")
                self.assertEqual(res.status_code, 200, res.get_json(silent=True))
                for quality in (75, 50):
                    got = self.reveal(self.bob, whatsapp(res.data, quality=quality))
                    self.assertEqual(got.json["message"], "Meet me at five")

    def test_manual_password_survives_whatsapp_photo(self):
        res = self.hide(self.alice, self.big, password="our shared password", message="Café ☕ 12345")
        self.assertEqual(res.status_code, 200, res.get_json(silent=True))
        got = self.reveal(self.bob, whatsapp(res.data, quality=60), password="our shared password")
        self.assertEqual(got.json["message"], "Café ☕ 12345")
        wrong = self.reveal(self.bob, whatsapp(res.data, quality=60), password="not the password")
        self.assertEqual(wrong.status_code, 401)

    def test_png_as_a_file_works_but_png_as_a_photo_is_explained(self):
        res = self.hide(self.alice, self.big, fmt="PNG", password="our shared password")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.reveal(self.bob, res.data, password="our shared password").json["message"], "Meet me at five")  # sent as a Document
        lost = self.reveal(self.bob, whatsapp(res.data), password="our shared password")                                      # sent as a photo
        self.assertEqual(lost.status_code, 400)
        self.assertEqual(lost.json["code"], "no_message")
        self.assertIn("WhatsApp", lost.json["error"])
        self.assertIn("WhatsApp-safe", lost.json["error"])

    def test_capacity_reports_the_shrunk_size(self):
        cap = self.alice.post("/api/image/capacity", data={"image": upload(self.big, "big.png"), "format": "JPEG", "encrypted": "1"},
                              content_type="multipart/form-data").json
        self.assertTrue(cap["ok"] and cap["can_embed"] and cap["resized"])
        self.assertEqual((cap["width"], cap["height"]), (1024, 683))
        png = self.alice.post("/api/image/capacity", data={"image": upload(self.big, "big.png"), "format": "PNG", "encrypted": "1"},
                              content_type="multipart/form-data").json
        self.assertFalse(png["resized"])
        self.assertGreater(png["max_message_bytes"], 100 * cap["max_message_bytes"] // 10)

    def test_gallery_lists_both_capacities(self):
        item = self.alice.get("/api/gallery").json["items"][0]["png_capacity"]
        self.assertGreater(item["locked"], 50_000)
        self.assertTrue(0 < item["jpeg_locked"] < 2_000)

    def test_phone_sized_message_limit_is_enforced_not_silent(self):
        res = self.hide(self.alice, self.big, password="our shared password", message="x" * 5000)
        self.assertEqual(res.status_code, 400)
        self.assertIn("do not fit", res.get_json()["error"])


class HeicAndPhoneJpegTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        website.app.config.update(TESTING=True)
        cls.client = website.app.test_client()
        register(cls.client, "heic-user@example.com", "Hana")

    def hide(self, data, name, fmt):
        return self.client.post("/api/hide", data={"carrier": "image", "message": "from an iPhone", "format": fmt, "password": "heic password",
                                                    "image": upload(data, name)}, content_type="multipart/form-data")

    def test_heic_cover_for_every_output(self):
        data = HEIC.read_bytes()
        for fmt in ("PNG", "JPEG", "BMP"):
            with self.subTest(output=fmt):
                res = self.hide(data, "IMG_0001.HEIC", fmt)
                self.assertEqual(res.status_code, 200, res.get_json(silent=True))
                back = self.client.post("/api/reveal", data={"carrier": "image", "password": "heic password", "image": upload(res.data, "x")},
                                        content_type="multipart/form-data")
                self.assertEqual(back.json["message"], "from an iPhone")

    def test_heic_preview_is_a_picture_the_browser_can_show(self):
        res = self.client.post("/api/image/preview", data={"image": upload(HEIC.read_bytes(), "IMG_0001.HEIC")}, content_type="multipart/form-data")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, "image/jpeg")
        self.assertEqual(Image.open(io.BytesIO(res.data)).format, "JPEG")

    def test_heic_capacity_is_reported(self):
        cap = self.client.post("/api/image/capacity", data={"image": upload(HEIC.read_bytes(), "a.heic"), "format": "PNG", "encrypted": "1"},
                               content_type="multipart/form-data").json
        self.assertTrue(cap["ok"] and cap["can_embed"])

    def test_mpo_phone_jpeg(self):
        im = photo(800, 600, seed=3)
        mpo = encode(im, "MPO", save_all=True, append_images=[im.resize((80, 60))], quality=90)
        res = self.hide(mpo, "photo.jpg", "JPEG")
        self.assertEqual(res.status_code, 200, res.get_json(silent=True))

    def test_not_an_image_gets_a_clear_message(self):
        res = self.hide(b"this is not a picture", "notes.heic", "PNG")
        self.assertEqual(res.status_code, 400)
        self.assertTrue(res.get_json()["error"])


class EmailCodeTests(unittest.TestCase):
    """Sign-up code by e-mail. The default is 'auto': codes switch on as soon as a sender mailbox is configured."""

    def setUp(self):
        website.app.config.update(TESTING=True)
        self.sent = []
        self.patches = [
            mock.patch.object(website, "VERIFY_EMAIL", True),
            mock.patch.object(website.mailer, "configured", return_value=True),
            mock.patch.object(website.mailer, "send", side_effect=lambda to, subject, text: self.sent.append((to, subject, text))),
        ]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

    def code(self):
        return re.search(r"\b(\d{6})\b", self.sent[-1][2]).group(1)

    def test_register_verify_login(self):
        c = website.app.test_client()
        r = c.post("/api/auth/register", json={"handle": "code.user@example.com", "first_name": "Cody", "last_name": "T", "password": PASSWORD})
        self.assertTrue(r.json["ok"] and r.json["verify"] and r.json["mail_sent"], r.json)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.sent[0][0], "code.user@example.com")
        self.assertNotIn("code", r.json)                                    # the code is never sent to the browser
        self.assertEqual(c.get("/api/me").json["user"], None)               # not signed in before the code
        bad = c.post("/api/auth/verify", json={"handle": "code.user@example.com", "code": "000000" if self.code() != "000000" else "111111"})
        self.assertFalse(bad.json["ok"])
        good = c.post("/api/auth/verify", json={"handle": "code.user@example.com", "code": self.code()})
        self.assertTrue(good.json["ok"], good.json)
        self.assertEqual(c.get("/api/me").json["user"]["handle"], "code.user@example.com")
        again = website.app.test_client().post("/api/auth/login", json={"handle": "code.user@example.com", "password": PASSWORD})
        self.assertTrue(again.json["ok"])

    def test_unconfirmed_account_gets_a_new_code_on_sign_in(self):
        c = website.app.test_client()
        c.post("/api/auth/register", json={"handle": "late.user@example.com", "first_name": "Lia", "last_name": "T", "password": PASSWORD})
        website.db.run("UPDATE users SET code_sent=NULL WHERE handle=?", "late.user@example.com")   # skip the 45 s wait
        r = website.app.test_client().post("/api/auth/login", json={"handle": "late.user@example.com", "password": PASSWORD})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json["code"], "unverified")
        self.assertTrue(r.json["mail_sent"])
        self.assertEqual(len(self.sent), 2)

    def test_gmail_dots_and_plus_tags_are_one_account(self):
        c = website.app.test_client()
        c.post("/api/auth/register", json={"handle": "john.doe+x@gmail.com", "first_name": "J", "last_name": "D", "password": PASSWORD})
        self.assertEqual(self.sent[-1][0], "johndoe@gmail.com")

    def test_mail_failure_is_reported_not_hidden(self):
        with mock.patch.object(website.mailer, "send", side_effect=mailer.MailError("The mail server rejected the sender's username or password.")):
            r = website.app.test_client().post("/api/auth/register", json={"handle": "fail.user@example.com", "first_name": "F", "last_name": "U", "password": PASSWORD})
        self.assertEqual(r.status_code, 502)
        self.assertIn("rejected", r.json["error"])


class MailerSettingsTests(unittest.TestCase):
    def test_gmail_app_password_spaces_are_ignored(self):
        env = {"SMTP_USER": "me@gmail.com", "SMTP_PASS": "abcd efgh ijkl mnop", "SMTP_HOST": "", "SMTP_PORT": "", "MAIL_FROM": ""}
        with mock.patch.dict(os.environ, env), mock.patch.object(mailer, "ENV_FILE", Path("/nonexistent/mail.env")):
            c = mailer.config()
            self.assertEqual(c["SMTP_PASS"], "abcdefghijklmnop")
            self.assertEqual(c["SMTP_HOST"], "smtp.gmail.com")
            self.assertTrue(mailer.configured())

    def test_not_configured_without_credentials(self):
        env = {k: "" for k in mailer.KEYS}
        with mock.patch.dict(os.environ, env), mock.patch.object(mailer, "ENV_FILE", Path("/nonexistent/mail.env")):
            self.assertFalse(mailer.configured())
            # The project's sender address (and so Gmail's host) is built in; only the App Password must be set.
            self.assertEqual(set(mailer.missing()), {"SMTP_PASS"})
            with self.assertRaises(mailer.MailError):
                mailer.send("a@b.co", "s", "t")

    def test_settings_file_is_read(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "mail.env"
            f.write_text('# comment\nSMTP_USER="sender@example.org"\nSMTP_PASS=secret\nSMTP_HOST=mail.example.org\nSMTP_PORT=2525\n')
            env = {k: "" for k in mailer.KEYS}
            with mock.patch.dict(os.environ, env), mock.patch.object(mailer, "ENV_FILE", f):
                c = mailer.config()
                self.assertEqual((c["SMTP_USER"], c["SMTP_HOST"], c["SMTP_PORT"], c["MAIL_FROM"]), ("sender@example.org", "mail.example.org", 2525, "sender@example.org"))


try:
    from aiosmtpd.controller import Controller
    from aiosmtpd.smtp import AuthResult, LoginPassword
except ImportError:      # pragma: no cover - optional test dependency (pip install aiosmtpd)
    Controller = None


@unittest.skipIf(Controller is None, "pip install aiosmtpd to run the real SMTP conversation test")
class RealSmtpConversationTests(unittest.TestCase):
    """The real mailer talks real SMTP (STARTTLS + login) to a local test server and the code arrives in the 'inbox'."""

    @classmethod
    def setUpClass(cls):
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import NameOID
        import datetime
        cls.tmp = tempfile.TemporaryDirectory()
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
        now = datetime.datetime.now(datetime.timezone.utc)
        cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(1)
                .not_valid_before(now - datetime.timedelta(days=1)).not_valid_after(now + datetime.timedelta(days=2))
                .sign(key, hashes.SHA256()))
        cls.crt, cls.key = Path(cls.tmp.name, "c.pem"), Path(cls.tmp.name, "k.pem")
        cls.crt.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        cls.key.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption()))
        server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_ctx.load_cert_chain(cls.crt, cls.key)
        cls.inbox = []

        class Handler:
            async def handle_DATA(self, server, session, envelope):
                cls.inbox.append((envelope.mail_from, envelope.rcpt_tos, envelope.content.decode("utf8", "replace")))
                return "250 OK"

        def authenticator(server, session, envelope, mechanism, auth_data):
            ok = isinstance(auth_data, LoginPassword) and auth_data.login == b"sender@example.org" and auth_data.password == b"correct-app-password"
            return AuthResult(success=ok, handled=False)

        import socket
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            cls.port = probe.getsockname()[1]
        cls.server = Controller(Handler(), hostname="127.0.0.1", port=cls.port, tls_context=server_ctx, require_starttls=True,
                                authenticator=authenticator, auth_required=True)
        cls.server.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.stop()
        cls.tmp.cleanup()

    def settings(self, password="correct-app-password"):
        env = {"SMTP_USER": "sender@example.org", "SMTP_PASS": password, "SMTP_HOST": "127.0.0.1", "SMTP_PORT": str(self.port), "MAIL_FROM": ""}
        unverified = ssl._create_unverified_context     # the test server's certificate is self-signed
        return (mock.patch.dict(os.environ, env), mock.patch.object(mailer, "ENV_FILE", Path("/nonexistent/mail.env")),
                mock.patch.object(mailer.ssl, "create_default_context", side_effect=lambda *a, **k: unverified()))

    def test_code_mail_is_delivered(self):
        a, b, c = self.settings()
        with a, b, c:
            mailer.check_login()
            mailer.send("friend@example.com", "123456 is your Stego Studio code", "Your code is 123456")
        sender, rcpts, body = self.inbox[-1]
        self.assertEqual(rcpts, ["friend@example.com"])
        self.assertIn("123456", body)

    def test_wrong_app_password_is_explained(self):
        a, b, c = self.settings(password="the normal gmail password")
        with a, b, c, self.assertRaises(mailer.MailError) as ctx:
            mailer.send("friend@example.com", "s", "t")
        self.assertIn("App Password", str(ctx.exception))

    def test_full_signup_through_the_website_and_real_smtp(self):
        a, b, c = self.settings()
        with a, b, c, mock.patch.object(website, "VERIFY_EMAIL", True):
            client = website.app.test_client()
            r = client.post("/api/auth/register", json={"handle": "real.smtp@example.com", "first_name": "Sam", "last_name": "T", "password": PASSWORD})
            self.assertTrue(r.json["ok"] and r.json["mail_sent"], r.json)
            sender, rcpts, body = self.inbox[-1]
            self.assertEqual(rcpts, ["real.smtp@example.com"])
            code = re.search(r"\b(\d{6})\b", body).group(1)
            self.assertTrue(client.post("/api/auth/verify", json={"handle": "real.smtp@example.com", "code": code}).json["ok"])


if __name__ == "__main__":
    unittest.main()
