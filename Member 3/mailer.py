"""Send e-mail through SMTP.

Settings come from environment variables or from data/mail.env (see mail.env.example). The easiest way to
create that file is:   python setup_email.py
  SMTP_USER  the account that sends (e.g. you@gmail.com)
  SMTP_PASS  its password; for Gmail this must be an App Password, not the normal one
  SMTP_HOST  default smtp.gmail.com for Gmail addresses
  SMTP_PORT  587 (STARTTLS, default) or 465 (SSL)
  MAIL_FROM  sender address shown to the recipient, defaults to SMTP_USER

In GitHub Codespaces you can instead add SMTP_USER and SMTP_PASS as Codespaces secrets (GitHub > Settings >
Codespaces > Secrets); they reach the server as environment variables and no file is needed.
"""
from __future__ import annotations

import os
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path

DATA = Path(os.environ.get("STEGO_DATA_DIR", str(Path(__file__).resolve().parent / "data"))).resolve()
ENV_FILE = DATA / "mail.env"
KEYS = ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASS", "MAIL_FROM")


class MailError(Exception):
    """Message is safe to show to the user."""


def config() -> dict:
    cfg = {k: os.environ.get(k, "") for k in KEYS}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if k in KEYS and not cfg[k]:
                cfg[k] = v
    if not cfg["SMTP_USER"]:
        cfg["SMTP_USER"] = "hraibec@gmail.com"
    cfg["SMTP_USER"] = cfg["SMTP_USER"].strip()
    if cfg["SMTP_USER"].lower().endswith(("@gmail.com", "@googlemail.com")):
        cfg["SMTP_HOST"] = cfg["SMTP_HOST"] or "smtp.gmail.com"
        cfg["SMTP_PASS"] = cfg["SMTP_PASS"].replace(" ", "")   # Google shows App Passwords in groups of four; the spaces are not part of it
    try:
        cfg["SMTP_PORT"] = int(cfg["SMTP_PORT"] or 587)
    except ValueError:
        cfg["SMTP_PORT"] = 587
    cfg["MAIL_FROM"] = cfg["MAIL_FROM"] or cfg["SMTP_USER"]
    return cfg


def configured() -> bool:
    c = config()
    return bool(c["SMTP_HOST"] and c["SMTP_USER"] and c["SMTP_PASS"])


def missing() -> list[str]:
    """Which settings are still missing (empty when e-mail is ready)."""
    c = config()
    return [k for k in ("SMTP_USER", "SMTP_PASS", "SMTP_HOST") if not c[k]]


def _connect(c: dict):
    """An open, logged-in SMTP connection (caller closes it)."""
    ctx = ssl.create_default_context()
    try:
        if c["SMTP_PORT"] == 465:
            s = smtplib.SMTP_SSL(c["SMTP_HOST"], 465, timeout=20, context=ctx)
        else:
            s = smtplib.SMTP(c["SMTP_HOST"], c["SMTP_PORT"], timeout=20)
            s.ehlo()
            if not s.has_extn("starttls"):       # never send the password over an unencrypted connection
                s.close()
                raise MailError("The mail server does not offer an encrypted connection (STARTTLS); use port 587 or 465.")
            s.starttls(context=ctx)
            s.ehlo()
        s.login(c["SMTP_USER"], c["SMTP_PASS"])
        return s
    except MailError:
        raise
    except smtplib.SMTPAuthenticationError:
        raise MailError("The mail server rejected the sender's username or password. For Gmail, use an App Password "
                        "(a 16-letter password made at myaccount.google.com/apppasswords), not the normal one.") from None
    except (smtplib.SMTPException, OSError) as exc:
        raise MailError(f"Could not reach the mail server: {exc}") from None


def check_login() -> None:
    """Log in to the mail server without sending anything. Raises MailError with the reason when it fails."""
    if not configured():
        raise MailError("E-mail is not set up on this server.")
    _connect(config()).quit()


def send(to: str, subject: str, text: str) -> None:
    c = config()
    if not configured():
        raise MailError("E-mail is not set up on this server.")
    msg = EmailMessage()
    msg["From"] = f"Stego Studio <{c['MAIL_FROM']}>"
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    s = _connect(c)
    try:
        s.send_message(msg)
    except (smtplib.SMTPException, OSError) as exc:
        raise MailError(f"Could not send the e-mail: {exc}") from None
    finally:
        try:
            s.quit()
        except (smtplib.SMTPException, OSError):
            pass
