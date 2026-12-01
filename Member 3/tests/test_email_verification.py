"""Automated tests for the mandatory 6-digit e-mail verification.

Run from the 'Member 3' folder:
    py -m unittest discover -s tests -v

Nothing here sends a real e-mail or touches real accounts: the mail sender is replaced by a recorder, the SMTP
conversation is checked against a fake server object, and everything runs in a temporary database. The other
test files switch verification off (STEGO_VERIFY_EMAIL=0) because they create many throw-away accounts; these
tests switch it back on for the website they use, exactly as it is on a real server.
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest
import uuid
from datetime import timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_TMP = tempfile.TemporaryDirectory(prefix="stego-mailtest-")
os.environ.setdefault("STEGO_DATA_DIR", _TMP.name)
os.environ.setdefault("STEGO_VERIFY_EMAIL", "0")   # only so that importing app works whichever test file runs first
import app as website  # noqa: E402
import mailer  # noqa: E402
import db  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402

PASSWORD = "ExamplePassword123!"


class Inbox:
    """Stands in for the mail server: remembers every message that would have been sent."""

    def __init__(self):
        self.sent = []

    def send(self, to, subject, text):
        self.sent.append((to, subject, text))

    def codes(self, to):
        return [re.search(r"\b(\d{6})\b", subject).group(1) for addr, subject, _ in self.sent if addr == to]

    def last_code(self, to):
        return self.codes(to)[-1]


class VerificationTests(unittest.TestCase):
    def setUp(self):
        website.app.config.update(TESTING=True)
        self.inbox = Inbox()
        for patcher in (mock.patch.object(website, "VERIFY_EMAIL", True),
                        mock.patch.object(website.mailer, "configured", return_value=True),
                        mock.patch.object(website.mailer, "send", side_effect=self.inbox.send)):
            patcher.start()
            self.addCleanup(patcher.stop)
        website.attempts.clear()
        self.client = website.app.test_client()
        self.email = f"verify-{uuid.uuid4().hex[:10]}@example.com"

    def register(self, client=None, email=None):
        return (client or self.client).post("/api/auth/register", json={
            "handle": email or self.email, "first_name": "Vera", "last_name": "Test", "password": PASSWORD})

    def verify(self, code, email=None, client=None):
        return (client or self.client).post("/api/auth/verify", json={"handle": email or self.email, "code": code})

    def login(self, email=None, client=None):
        return (client or self.client).post("/api/auth/login", json={"handle": email or self.email, "password": PASSWORD})

    def signed_in(self, client=None):
        return (client or self.client).get("/api/me").get_json()["user"] is not None

    def can_use_the_app(self, client=None):
        return (client or self.client).get("/api/gallery").status_code == 200

    # ------------------------------------------------------------ it is on by default
    def test_verification_is_on_by_default_even_without_a_mailbox(self):
        def verify_flag(**env):
            clean = {k: v for k, v in os.environ.items() if k not in ("STEGO_VERIFY_EMAIL", "SMTP_USER", "SMTP_PASS")}
            with tempfile.TemporaryDirectory() as data:
                run = subprocess.run([sys.executable, "-c", "import app; print(app.VERIFY_EMAIL)"], cwd=ROOT, capture_output=True,
                                     text=True, timeout=120, env={**clean, "STEGO_DATA_DIR": data, **env})
            self.assertEqual(run.returncode, 0, run.stderr)
            return run.stdout.strip().splitlines()[-1]
        self.assertEqual(verify_flag(), "True")                         # nothing configured: still mandatory
        self.assertEqual(verify_flag(STEGO_VERIFY_EMAIL="1"), "True")
        self.assertEqual(verify_flag(STEGO_VERIFY_EMAIL="0"), "False")  # the explicit test-only switch

    # ------------------------------------------------------------ sign-up
    def test_sign_up_e_mails_a_six_digit_code_and_does_not_sign_in(self):
        res = self.register()
        body = res.get_json()
        self.assertEqual((res.status_code, body["ok"], body["verify"], body["mail_sent"]), (200, True, True, True))
        self.assertEqual(len(self.inbox.sent), 1)
        to, subject, text = self.inbox.sent[0]
        self.assertEqual(to, self.email)
        self.assertRegex(subject, r"^\d{6} is your Stego Studio code$")
        self.assertIn(self.inbox.last_code(self.email), text)
        self.assertIn("expires in 10 minutes", text)
        self.assertFalse(self.signed_in())
        self.assertFalse(self.can_use_the_app())
        self.assertEqual(self.client.get("/api/gallery").get_json()["code"], "auth")

    def test_the_code_never_appears_in_any_response(self):
        responses = [self.register(), self.login(), self.client.post("/api/auth/resend", json={"handle": self.email})]
        code = self.inbox.last_code(self.email)
        for res in responses:
            self.assertNotIn(code, res.get_data(as_text=True))

    def test_the_code_is_stored_only_as_a_hash(self):
        self.register()
        row = db.one("SELECT code_hash FROM users WHERE handle=?", self.email)
        self.assertNotIn(self.inbox.last_code(self.email), row["code_hash"])

    # ------------------------------------------------------------ unverified users cannot get in
    def test_an_unverified_user_cannot_log_in_even_with_the_right_password(self):
        self.register()
        res = self.login()
        self.assertEqual((res.status_code, res.get_json()["code"]), (403, "unverified"))
        self.assertFalse(self.signed_in())
        self.assertFalse(self.can_use_the_app())

    def test_a_wrong_password_does_not_reveal_that_the_account_is_unverified(self):
        self.register()
        res = self.client.post("/api/auth/login", json={"handle": self.email, "password": "nope-nope-nope"})
        self.assertEqual((res.status_code, res.get_json()["code"]), (401, "auth"))

    def test_signing_in_to_an_unverified_account_sends_a_fresh_code(self):
        self.register()
        with mock.patch.object(website, "_now", return_value=website._now() + timedelta(seconds=website.CODE_RESEND_SEC + 1)):
            res = self.login()
        self.assertEqual(res.get_json()["code"], "unverified")
        self.assertTrue(res.get_json()["mail_sent"])
        self.assertEqual(len(self.inbox.codes(self.email)), 2)

    def test_a_stale_session_of_an_unconfirmed_account_is_dropped(self):
        self.register()
        user = db.one("SELECT id FROM users WHERE handle=?", self.email)
        with self.client.session_transaction() as s:
            s["uid"] = user["id"]
        self.assertFalse(self.signed_in())
        self.assertFalse(self.can_use_the_app())

    # ------------------------------------------------------------ the code
    def test_wrong_code_is_refused_and_the_right_one_signs_in_once(self):
        self.register()
        code = self.inbox.last_code(self.email)
        wrong = "000000" if code != "000000" else "111111"
        res = self.verify(wrong)
        self.assertEqual((res.status_code, res.get_json()["code"]), (400, "wrong"))
        self.assertFalse(self.signed_in())
        res = self.verify(code)
        self.assertTrue(res.get_json()["ok"])
        self.assertTrue(self.signed_in())
        self.assertTrue(self.can_use_the_app())
        # the code cannot be used again, and normal sign-in now works
        self.assertEqual(self.verify(code, client=website.app.test_client()).get_json()["code"], "verified")
        other = website.app.test_client()
        self.assertTrue(self.login(client=other).get_json()["ok"])
        self.assertTrue(self.can_use_the_app(other))

    def test_the_code_expires_after_ten_minutes(self):
        self.register()
        code = self.inbox.last_code(self.email)
        issued = website._now()
        with mock.patch.object(website, "_now", return_value=issued + timedelta(minutes=website.CODE_TTL_MIN, seconds=1)):
            res = self.verify(code)
        self.assertEqual((res.status_code, res.get_json()["code"]), (400, "expired"))
        self.assertFalse(self.signed_in())
        with mock.patch.object(website, "_now", return_value=issued + timedelta(minutes=website.CODE_TTL_MIN - 1)):
            self.assertTrue(self.verify(code).get_json()["ok"])     # still fine just before it runs out

    def test_a_new_code_can_be_requested_after_expiry(self):
        self.register()
        old = self.inbox.last_code(self.email)
        later = website._now() + timedelta(minutes=website.CODE_TTL_MIN + 1)
        with mock.patch.object(website, "_now", return_value=later):
            self.assertEqual(self.verify(old).get_json()["code"], "expired")
            self.assertTrue(self.client.post("/api/auth/resend", json={"handle": self.email}).get_json()["ok"])
            fresh = self.inbox.last_code(self.email)
            self.assertTrue(self.verify(fresh).get_json()["ok"])

    def test_five_wrong_tries_lock_that_code(self):
        self.register()
        code = self.inbox.last_code(self.email)
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(website.CODE_MAX_TRIES):
            self.assertEqual(self.verify(wrong).get_json()["code"], "wrong")
        res = self.verify(code)             # even the right code no longer works
        self.assertEqual((res.status_code, res.get_json()["code"]), (400, "expired"))
        self.assertFalse(self.signed_in())

    def test_codes_must_be_exactly_six_digits(self):
        self.register()
        for bad in ("", "12345", "1234567", "abcdef"):
            with self.subTest(code=bad):
                self.assertFalse(self.verify(bad).get_json()["ok"])
        self.assertFalse(self.signed_in())

    def test_asking_again_too_soon_is_refused(self):
        self.register()
        res = self.client.post("/api/auth/resend", json={"handle": self.email})
        self.assertEqual((res.status_code, res.get_json()["code"]), (429, "slow_down"))
        self.assertEqual(len(self.inbox.codes(self.email)), 1)

    def test_one_connection_cannot_make_the_site_e_mail_endless_codes(self):
        for n in range(website.CODE_IP_LIMIT):
            self.assertEqual(self.register(email=f"bulk{n}-{uuid.uuid4().hex[:6]}@example.com").status_code, 200)
        res = self.register(email=f"bulk-last-{uuid.uuid4().hex[:6]}@example.com")
        self.assertEqual((res.status_code, res.get_json()["code"]), (429, "slow_down"))

    # ------------------------------------------------------------ when mail does not work
    def test_if_the_mail_cannot_be_sent_the_user_is_told_and_gets_no_access(self):
        with mock.patch.object(website.mailer, "send", side_effect=mailer.MailError("Could not reach the mail server")):
            res = self.register()
        self.assertEqual((res.status_code, res.get_json()["code"]), (502, "mail"))
        self.assertFalse(self.signed_in())
        self.assertEqual(self.login().status_code, 403)

    def test_without_a_sender_mailbox_nobody_can_register(self):
        with mock.patch.object(website.mailer, "configured", return_value=False), mock.patch.object(website, "CONSOLE_CODE_DEMO", False):
            res = self.register()
        self.assertEqual((res.status_code, res.get_json()["code"]), (503, "mail"))
        self.assertIsNone(db.one("SELECT id FROM users WHERE handle=?", self.email))
        self.assertEqual(self.inbox.sent, [])

    # ------------------------------------------------------------ accounts made before verification existed
    def test_an_older_account_must_confirm_its_e_mail_before_it_can_sign_in_again(self):
        db.run("INSERT INTO users(handle,is_email,first_name,last_name,password_hash,verified,email_confirmed) VALUES (?,?,?,?,?,1,0)",
               self.email, 1, "Old", "Timer", generate_password_hash(PASSWORD))
        res = self.login()
        self.assertEqual((res.status_code, res.get_json()["code"]), (403, "unverified"))
        self.assertTrue(res.get_json()["mail_sent"])
        self.assertFalse(self.can_use_the_app())
        self.assertTrue(self.verify(self.inbox.last_code(self.email)).get_json()["ok"])
        self.assertTrue(self.can_use_the_app())

    def test_nobody_else_can_take_over_an_existing_account_by_registering_again(self):
        db.run("INSERT INTO users(handle,is_email,first_name,last_name,password_hash,verified,email_confirmed) VALUES (?,?,?,?,?,1,1)",
               self.email, 1, "Real", "Owner", generate_password_hash(PASSWORD))
        res = self.register()
        self.assertEqual(res.get_json()["code"], "exists")
        self.assertEqual(self.inbox.sent, [])

    def test_an_unverified_receiver_cannot_be_chosen_for_automatic_delivery(self):
        sender = website.app.test_client()
        sender_email = f"sender-{uuid.uuid4().hex[:8]}@example.com"
        self.register(client=sender, email=sender_email)
        self.assertTrue(self.verify(self.inbox.last_code(sender_email), email=sender_email, client=sender).get_json()["ok"])
        self.register()                       # the receiver never confirms
        res = sender.post("/api/hide", data={"carrier": "text", "cover": "Hello there.", "message": "hi", "automatic": "1",
                                             "recipient": self.email, "external_only": "1"})
        self.assertEqual(res.status_code, 400)
        self.assertIn("verified", res.get_json()["error"])


class GmailSmtpTests(unittest.TestCase):
    """The SMTP conversation, against a fake server: encrypted first, then login, then the message."""

    class FakeSMTP:
        log = []

        def __init__(self, host, port, timeout=None):
            self.log.append(("connect", host, port))

        def ehlo(self):
            self.log.append(("ehlo",))

        def has_extn(self, name):
            return name == "starttls"

        def starttls(self, context=None):
            self.log.append(("starttls", context is not None and context.check_hostname))

        def login(self, user, password):
            self.log.append(("login", user, password))

        def send_message(self, msg):
            self.log.append(("send", msg["From"], msg["To"], msg["Subject"], msg.get_content()))

        def quit(self):
            self.log.append(("quit",))

        def close(self):
            self.log.append(("close",))

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env_file = Path(self.tmp.name) / "mail.env"
        for name in ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASS", "MAIL_FROM"):
            patcher = mock.patch.dict(os.environ, {name: ""})
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(mailer, "ENV_FILE", self.env_file)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.FakeSMTP.log = []
        patcher = mock.patch("smtplib.SMTP", self.FakeSMTP)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_gmail_message_goes_over_starttls_with_the_app_password_without_spaces(self):
        self.env_file.write_text("SMTP_USER=sender@gmail.com\nSMTP_PASS=abcd efgh ijkl mnop\n", encoding="utf-8")
        self.assertTrue(mailer.configured())
        mailer.send("someone@example.com", "123456 is your Stego Studio code", "Your code is 123456")
        kinds = [entry[0] for entry in self.FakeSMTP.log]
        self.assertEqual(kinds, ["connect", "ehlo", "starttls", "ehlo", "login", "send", "quit"])   # encrypted BEFORE the password
        self.assertEqual(self.FakeSMTP.log[0], ("connect", "smtp.gmail.com", 587))
        self.assertEqual(self.FakeSMTP.log[2], ("starttls", True))                                  # certificate is checked
        self.assertEqual(self.FakeSMTP.log[4], ("login", "sender@gmail.com", "abcdefghijklmnop"))
        _, sender, to, subject, body = self.FakeSMTP.log[5]
        self.assertEqual((sender, to, subject), ("Stego Studio <sender@gmail.com>", "someone@example.com", "123456 is your Stego Studio code"))
        self.assertIn("123456", body)

    def test_spaces_in_the_app_password_are_ignored_even_when_the_host_is_given(self):
        self.env_file.write_text("SMTP_USER=sender@gmail.com\nSMTP_PASS=\"abcd efgh ijkl mnop\"\nSMTP_HOST=smtp.gmail.com\nSMTP_PORT=587\n",
                                 encoding="utf-8")
        self.assertEqual(mailer.config()["SMTP_PASS"], "abcdefghijklmnop")

    def test_it_is_not_configured_until_the_file_has_both_address_and_password(self):
        self.assertFalse(mailer.configured())
        self.env_file.write_text("SMTP_USER=sender@gmail.com\n", encoding="utf-8")
        self.assertFalse(mailer.configured())
        self.assertEqual(mailer.missing(), ["SMTP_PASS"])

    def test_a_server_without_starttls_is_refused_before_the_password_is_sent(self):
        self.env_file.write_text("SMTP_USER=sender@gmail.com\nSMTP_PASS=abcdefghijklmnop\n", encoding="utf-8")
        with mock.patch.object(self.FakeSMTP, "has_extn", return_value=False), self.assertRaises(mailer.MailError):
            mailer.send("someone@example.com", "x", "y")
        self.assertNotIn("login", [entry[0] for entry in self.FakeSMTP.log])


class SecretsStayOutOfGitTests(unittest.TestCase):
    def test_the_mail_password_file_is_ignored_by_git_and_no_password_is_in_the_source(self):
        repo = ROOT.parent
        ignore = (repo / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("Member 3/data/", ignore)
        self.assertIn("mail.env", ignore)
        placeholders = {"abcd efgh ijkl mnop", "abcdefghijklmnop", "your-app-password"}
        for path in list(ROOT.glob("*.py")) + list(ROOT.glob("*.example")) + [ROOT / "README.md", repo / "README.md"]:
            for value in re.findall(r"^\s*(?:set |export )?SMTP_PASS\s*=\s*[\"']?([^\"'\n]*)", path.read_text(encoding="utf-8"), re.M):
                self.assertIn(value.strip(), placeholders | {""}, f"{path.name} has a real-looking SMTP_PASS value")

if __name__ == "__main__":
    unittest.main()
