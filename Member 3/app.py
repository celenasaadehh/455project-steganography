"""Stego Studio: hide a secret message in a picture or a sentence, download it, reveal it later.

Run from this folder:  python app.py   then open http://127.0.0.1:5000
Image steganography comes from Member 1 (../Member 1/image_stego.py), text from
Member 2 (../Member 2/text_stega.py). Nothing is sent to anyone: Hide returns the
finished picture or text straight to the browser and Reveal reads an uploaded one.
Manual Hide/Reveal does not store message contents or passwords. Automatic mode stores
recipient-bound AES-GCM-wrapped secrets and carrier identifiers; inbox copies are optional.
"""
from __future__ import annotations

import base64
import io
import hashlib
import json
import os
import re
import secrets
import sys
import threading
import time
import urllib.parse
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps, lru_cache
from pathlib import Path

import numpy as np
from flask import Flask, abort, jsonify, make_response, render_template, request, send_file, session
from PIL import Image, ImageOps, UnidentifiedImageError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
from werkzeug.security import check_password_hash, generate_password_hash

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "Member 1"))
sys.path.insert(0, str(ROOT.parent / "Member 2"))
sys.path.insert(0, str(ROOT.parent / "Member 4"))
sys.path.append(str(ROOT.parent / "Member 5"))  # appended, so its helper modules never shadow the app's

import image_stego as img  # noqa: E402  (Member 1's module)
import text_stega as txt  # noqa: E402  (Member 2's text carrier)
import db  # noqa: E402
import mailer  # noqa: E402
from handles import normalize_handle  # noqa: E402  (shared with manage_users.py)
import member4  # noqa: E402  (Member 4: Learn tab + History tab)
import extras  # noqa: E402  (split secret, spread over pictures, QR code)
import imagegen  # noqa: E402  (new cover pictures from a prompt or at random)
import member5  # noqa: E402  (Member 5: Testing tab)

# E-mail verification is MANDATORY: nobody can use an account until they type the 6-digit code that was e-mailed to
# them. The sender mailbox is set up with "python setup_email.py" (it writes data/mail.env) or with SMTP_USER and
# SMTP_PASS in the environment. If it is missing, sign-up is refused instead of silently skipping verification.
# STEGO_VERIFY_EMAIL=0 exists ONLY for the automated tests, which create hundreds of throw-away accounts in a
# temporary database; never set it on a real server.
VERIFY_EMAIL = os.environ.get("STEGO_VERIFY_EMAIL", "1").strip().lower() not in ("0", "false", "no", "off")
# Console codes are deliberately opt-in, NOT real verification of email ownership.
CONSOLE_CODE_DEMO = os.environ.get("STEGO_CONSOLE_CODE_DEMO", "0") == "1"
ACCENTS = ("navy", "sky", "red", "green", "purple")  # app colour choices in Settings
CODE_TTL_MIN = 10        # a verification code is valid this long
CODE_RESEND_SEC = 45     # minimum gap between two codes for the same address
CODE_MAX_TRIES = 5
MIN_PASSWORD = 6         # shortest password Hide accepts (and accounts use)
TRY_WINDOW = 15 * 60     # wrong passwords are counted over this many seconds
TRY_LIMIT = 5            # wrong passwords allowed per account in that window...
TRY_LIMIT_IP = 20        # ...and per network address (stops spreading guesses over many accounts)
CODE_IP_LIMIT = 10       # verification e-mails per network address in TRY_WINDOW (stops using the site to spam inboxes)

GALLERY_DIR = ROOT / "static" / "gallery"       # the 10 built-in pictures
USER_GALLERY = db.DATA / "gallery"               # pictures users add to their own gallery
USER_GALLERY_MAX = 30
AVATARS = db.DATA / "avatars"
FORMATS = {"PNG": "png", "JPEG": "jpg", "BMP": "bmp"}


def _side(fmt: str):
    """JPEG is the "survives WhatsApp" mode: the picture is shrunk to a size chat apps do not resize."""
    return img.MESSENGER_MAX_SIDE if fmt == "JPEG" else None

MIMES = {"png": "image/png", "jpg": "image/jpeg", "bmp": "image/bmp"}


def _secret_key() -> bytes:
    db.DATA.mkdir(exist_ok=True)
    f = db.DATA / "secret.key"
    if not f.exists():
        f.write_bytes(secrets.token_bytes(32))
    return f.read_bytes()


db.init()
if VERIFY_EMAIL and not mailer.configured() and not CONSOLE_CODE_DEMO:
    print("\n*** WARNING: e-mail verification is required but no sender mailbox is set up (data/mail.env). "
          "Nobody can register until you run: python setup_email.py ***\n", flush=True)
if not VERIFY_EMAIL:
    # Test-only mode (see above): no account may sit in the "unverified" state, because that
    # state would let someone else re-register the same e-mail.
    db.run("UPDATE users SET verified=1, code_hash=NULL WHERE verified=0")
app = Flask(__name__)
app.secret_key = _secret_key()
app.config.update(
    MAX_CONTENT_LENGTH=img.MAX_FILE + 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
member4.init_app(app)  # Member 4: Learn + History (see ../Member 4/README.md)
member5.init_app(app)  # Member 5: Testing tab (see ../Member 5/README.md)
# Sessions are not permanent: the cookie ends when the browser closes, and the
# page itself signs out on every load, so users sign in each time they enter.


# ---------------------------------------------------------------- helpers

def fail(message: str, code: str = "error", status: int = 400):
    return jsonify(ok=False, error=message, code=code), status


def login_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        uid = session.get("uid")
        if not uid:
            return fail("Please sign in.", "auth", 401)
        account = db.one("SELECT verified,email_confirmed FROM users WHERE id=?", uid)
        if not account or not account["verified"] or (VERIFY_EMAIL and not account["email_confirmed"]):
            session.clear()
            return fail("Please verify your email and sign in.", "auth", 401)
        return fn(*a, **kw)
    return wrapper


def current_user():
    return db.one("SELECT * FROM users WHERE id=?", session["uid"])


def email_verified(user):
    """Demo-verified is NOT the same as proven ownership of an email address."""
    return bool(user and user["verified"] and (not VERIFY_EMAIL or user["email_confirmed"]))


def public_user(u: dict | None, me: bool = False):
    """What the browser sees of a user."""
    if not u:
        return None
    out = {
        "id": u["id"], "handle": u["handle"], "is_email": bool(u["is_email"]),
        "first_name": u["first_name"], "last_name": u["last_name"],
        "name": f"{u['first_name']} {u['last_name']}".strip(),
        "initials": (u["first_name"][:1] + u["last_name"][:1]).upper() or u["handle"][:2].upper(),
        "avatar": f"/avatars/{u['id']}?v={u['avatar']}" if u["avatar"] else None,
        "accent": u.get("accent") or "navy",
    }
    if me:
        out["created"] = u["created"]
    return out


def me_user():
    return public_user(current_user(), me=True)


def _user_by_handle(raw) -> dict | None:
    try:
        handle, _ = normalize_handle(raw or "")
    except ValueError:
        return None
    return db.one("SELECT * FROM users WHERE handle=?", handle)


def _upload(field: str) -> bytes | None:
    f = request.files.get(field)
    if f is None or not f.filename:
        return None
    return f.read()


def _unlink_quiet(path: Path):
    """Delete a file; on Windows a file still being served can be briefly locked, so never fail on it."""
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


class Attempts:
    """Counts wrong passwords in memory and blocks a key after too many in TRY_WINDOW seconds."""

    def __init__(self):
        self._fails: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def _recent(self, key: str, now: float) -> list[float]:
        times = [t for t in self._fails.get(key, []) if now - t < TRY_WINDOW]
        if times:
            self._fails[key] = times
        else:
            self._fails.pop(key, None)
        return times

    def wait(self, limits: dict[str, int]) -> int:
        """Seconds until the blocked key with the longest wait is free again (0 = not blocked)."""
        now = time.time()
        with self._lock:
            waits = [int(times[-limit] + TRY_WINDOW - now) + 1
                     for key, limit in limits.items() if len(times := self._recent(key, now)) >= limit]
        return max(waits, default=0)

    def fail(self, *keys: str):
        with self._lock:
            for key in keys:
                self._fails.setdefault(key, []).append(time.time())

    def clear(self, *keys: str):
        with self._lock:
            for key in keys or list(self._fails):
                self._fails.pop(key, None)


attempts = Attempts()


def _too_many(limits: dict[str, int]):
    """A 429 response if any of the keys is blocked, else None."""
    wait = attempts.wait(limits)
    if not wait:
        return None
    minutes = max(1, round(wait / 60))
    return fail(f"Too many wrong passwords. Try again in {minutes} minute{'s' if minutes > 1 else ''}.", "slow_down", 429)


def _ip() -> str:
    return request.remote_addr or "?"


def _password() -> str | None:
    pw = request.form.get("password", "")
    return pw or None


def gallery_index() -> list[dict]:
    try:
        return json.loads((GALLERY_DIR / "index.json").read_text())
    except FileNotFoundError:
        return []


def gallery_item(gid) -> dict | None:
    return next((g for g in gallery_index() if str(g["id"]) == str(gid)), None)


# ---------------------------------------------------------------- errors

@app.errorhandler(413)
def too_large(_):
    return fail("That file is too large. Please use an image under 40 MB.", "too_large", 413)


@app.errorhandler(404)
def not_found(_):
    if request.path.startswith(("/api/", "/avatars/", "/gallery/")):
        return fail("Not found.", "not_found", 404)
    return render_template("index.html", email_verification=VERIFY_EMAIL,
                           mail_delivery=mailer.configured(), console_code_demo=CONSOLE_CODE_DEMO), 404


@app.errorhandler(500)
def server_error(_):
    if request.path.startswith("/api/"):
        return fail("Something went wrong on the server. Please try again.", "server", 500)
    return "Something went wrong on the server.", 500


@app.errorhandler(img.DependencyError)
def missing_dependency(exc):
    # Only HEIC can raise this now (JPEG no longer needs a native helper).
    return fail(f"{exc} On the server, run: pip install -r requirements.txt", "server", 500)


@app.errorhandler(img.PasswordError)
@app.errorhandler(txt.TextPasswordError)
def password_error(exc):
    return fail(str(exc), "password", 401)


@app.errorhandler(img.StegoError)
@app.errorhandler(txt.TextStegoError)
def stego_error(exc):
    return fail(str(exc))


# ---------------------------------------------------------------- pages

@app.get("/")
def index():
    return render_template("index.html", email_verification=VERIFY_EMAIL,
                           mail_delivery=mailer.configured(), console_code_demo=CONSOLE_CODE_DEMO)


# ---------------------------------------------------------------- auth

def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _send_code(u: dict):
    """Create a fresh 6-digit code for an unverified account and e-mail it.

    Returns a JSON response: ok with verify=True, or a failure. The code itself is
    never returned to the browser. Console output is allowed ONLY with the explicit
    STEGO_CONSOLE_CODE_DEMO=1 setting (unsafe except on a local development machine).
    """
    if u["code_sent"]:
        age = (_now() - datetime.fromisoformat(u["code_sent"])).total_seconds()
        if age < CODE_RESEND_SEC:
            return fail(f"A code was just sent. Wait {int(CODE_RESEND_SEC - age) + 1} seconds before asking for another.", "slow_down", 429)
    if attempts.wait({f"code-ip:{_ip()}": CODE_IP_LIMIT}):
        return fail("Too many codes were requested from this connection. Try again in a few minutes.", "slow_down", 429)
    code = f"{secrets.randbelow(10**6):06d}"
    db.run("UPDATE users SET code_hash=?, code_expires=?, code_sent=?, code_attempts=0 WHERE id=?",
           generate_password_hash(code), (_now() + timedelta(minutes=CODE_TTL_MIN)).isoformat(), _now().isoformat(), u["id"])
    body = (f"Hi {u['first_name']},\n\nYour Stego Studio verification code is:\n\n    {code}\n\n"
            f"It expires in {CODE_TTL_MIN} minutes. If you did not create an account, ignore this e-mail.\n")
    if mailer.configured():
        try:
            mailer.send(u["handle"], f"{code} is your Stego Studio code", body)
        except mailer.MailError as exc:
            return fail(str(exc), "mail", 502)
        attempts.fail(f"code-ip:{_ip()}")
        return jsonify(ok=True, verify=True, email=u["handle"], mail_sent=True)
    if CONSOLE_CODE_DEMO:
        print(f"\n*** LOCAL DEMO ONLY — verification code for {u['handle']}: {code} ***\n", flush=True)
        return jsonify(ok=True, verify=True, email=u["handle"], mail_sent=False, console_demo=True)
    return fail("Email delivery is not configured. Ask the website owner to set up SMTP before registering.", "mail", 503)


@app.post("/api/auth/register")
def register():
    d = request.get_json(silent=True) or request.form
    try:
        handle, is_email = normalize_handle(d.get("handle", ""))
    except ValueError as exc:
        return fail(str(exc))
    if VERIFY_EMAIL and not mailer.configured() and not CONSOLE_CODE_DEMO:
        return fail("Email verification is enabled, but no email-sending account is configured. Ask the website owner to set up SMTP.", "mail", 503)
    first, last = (d.get("first_name") or "").strip()[:40], (d.get("last_name") or "").strip()[:40]
    pw = d.get("password") or ""
    if not first:
        return fail("Please enter your first name.")
    if len(pw) < MIN_PASSWORD:
        return fail(f"Use a password of at least {MIN_PASSWORD} characters.")
    existing = db.one("SELECT * FROM users WHERE handle=?", handle)
    if existing and (existing["verified"] or not VERIFY_EMAIL):
        return fail("That e-mail is already registered. Sign in instead.", "exists")
    if existing:  # verification on, started before but never verified: take the new details and send a new code
        db.run("UPDATE users SET first_name=?, last_name=?, password_hash=? WHERE id=?", first, last, generate_password_hash(pw), existing["id"])
        uid = existing["id"]
    else:
        uid = db.run("INSERT INTO users(handle,is_email,first_name,last_name,password_hash,verified) VALUES (?,?,?,?,?,0)",
                     handle, int(is_email), first, last, generate_password_hash(pw))
    if not VERIFY_EMAIL:
        db.run("UPDATE users SET verified=1 WHERE id=?", uid)
        session["uid"] = uid
        return jsonify(ok=True, user=me_user())
    return _send_code(db.one("SELECT * FROM users WHERE id=?", uid))


@app.post("/api/auth/verify")
def verify():
    d = request.get_json(silent=True) or request.form
    code = re.sub(r"\D", "", d.get("code") or "")
    u = _user_by_handle(d.get("handle"))
    if not u:
        return fail("Start by creating an account.", "no_user")
    if email_verified(u):
        return fail("This e-mail is already verified. Sign in.", "verified")
    if len(code) != 6:
        return fail("Enter the 6-digit code from the e-mail.")
    if not u["code_hash"] or _now() > datetime.fromisoformat(u["code_expires"]):
        return fail("That code has expired. Request a new one.", "expired")
    if u["code_attempts"] >= CODE_MAX_TRIES:
        return fail("Too many wrong tries. Request a new code.", "expired")
    if not check_password_hash(u["code_hash"], code):
        db.run("UPDATE users SET code_attempts=code_attempts+1 WHERE id=?", u["id"])
        left = CODE_MAX_TRIES - u["code_attempts"] - 1
        return fail("Wrong code." + (f" {left} tries left." if left else " Request a new code."), "wrong")
    db.run("UPDATE users SET verified=1, email_confirmed=1, code_hash=NULL, code_expires=NULL, code_attempts=0 WHERE id=?", u["id"])
    session["uid"] = u["id"]
    return jsonify(ok=True, user=me_user())


@app.post("/api/auth/resend")
def resend():
    d = request.get_json(silent=True) or request.form
    u = _user_by_handle(d.get("handle"))
    if not u:
        return fail("Start by creating an account.", "no_user")
    if email_verified(u):
        return fail("This e-mail is already verified. Sign in.", "verified")
    return _send_code(u)


@app.post("/api/auth/login")
def login():
    d = request.get_json(silent=True) or request.form
    try:
        handle, _ = normalize_handle(d.get("handle", ""))
    except ValueError:
        return fail("Wrong e-mail or password.", "auth", 401)
    keys = {f"login:{handle}": TRY_LIMIT, f"login-ip:{_ip()}": TRY_LIMIT_IP}
    if (blocked := _too_many(keys)):
        return blocked
    u = db.one("SELECT * FROM users WHERE handle=?", handle)
    if not u or not check_password_hash(u["password_hash"], d.get("password") or ""):
        attempts.fail(*keys)
        return fail("Wrong e-mail or password.", "auth", 401)
    attempts.clear(f"login:{handle}")
    if not u["verified"] and not VERIFY_EMAIL:
        db.run("UPDATE users SET verified=1 WHERE id=?", u["id"])
    elif not email_verified(u):
        res = _send_code(u)
        data = (res[0] if isinstance(res, tuple) else res).get_json() or {}
        sent = bool(data.get("ok") and data.get("mail_sent"))
        note = " We sent you a new code." if sent else (" " + data["error"] if not data.get("ok") else "")
        return jsonify(ok=False, code="unverified", email=handle, mail_sent=sent, error="Verify your e-mail first." + note), 403
    session["uid"] = u["id"]
    return jsonify(ok=True, user=public_user(u, me=True))


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@app.get("/api/me")
def me():
    if not session.get("uid"):
        return jsonify(ok=True, user=None)
    u = current_user()
    if not email_verified(u):
        session.clear()
        return jsonify(ok=True, user=None)
    pictures = db.one("SELECT COUNT(*) n FROM user_gallery WHERE user_id=?", u["id"])["n"]
    return jsonify(ok=True, user=public_user(u, me=True), pictures=pictures)


@app.post("/api/me")
@login_required
def update_me():
    d = request.get_json(silent=True) or request.form
    u = current_user()
    if "accent" in d:
        if d["accent"] not in ACCENTS:
            return fail("Unknown colour.")
        db.run("UPDATE users SET accent=? WHERE id=?", d["accent"], u["id"])
    first = (d.get("first_name") or u["first_name"]).strip()[:40]
    last = (d.get("last_name") or "").strip()[:40] if "last_name" in d else u["last_name"]
    if not first:
        return fail("First name cannot be empty.")
    if d.get("new_password"):
        if not check_password_hash(u["password_hash"], d.get("current_password") or ""):
            return fail("Your current password is wrong.", "password", 401)
        if len(d["new_password"]) < MIN_PASSWORD:
            return fail(f"Use a new password of at least {MIN_PASSWORD} characters.")
        db.run("UPDATE users SET password_hash=? WHERE id=?", generate_password_hash(d["new_password"]), u["id"])
    db.run("UPDATE users SET first_name=?, last_name=? WHERE id=?", first, last, u["id"])
    return jsonify(ok=True, user=me_user())


@app.post("/api/me/avatar")
@login_required
def set_avatar():
    data = _upload("avatar")
    if data is None:
        return fail("Choose a picture.")
    try:
        im = Image.open(io.BytesIO(data))
        im = ImageOps.exif_transpose(im).convert("RGB")
    except (UnidentifiedImageError, OSError):
        return fail("That file is not an image we can read.")
    im = ImageOps.fit(im, (256, 256), Image.LANCZOS)
    name = f"{session['uid']}-{uuid.uuid4().hex[:8]}.png"
    old = current_user()["avatar"]
    im.save(AVATARS / name, optimize=True)
    db.run("UPDATE users SET avatar=? WHERE id=?", name, session["uid"])
    if old:
        _unlink_quiet(AVATARS / old)
    return jsonify(ok=True, user=me_user())


@app.delete("/api/me/avatar")
@login_required
def clear_avatar():
    old = current_user()["avatar"]
    db.run("UPDATE users SET avatar=NULL WHERE id=?", session["uid"])
    if old:
        _unlink_quiet(AVATARS / old)
    return jsonify(ok=True, user=me_user())


@app.get("/api/me/export")
@login_required
def export_me():
    """Download everything the server knows about the account, as JSON."""
    uid = session["uid"]
    data = {
        "exported": _now().isoformat(timespec="seconds") + "Z",
        "account": me_user(),
        "gallery": [g for g in _gallery_items(uid) if g["own"]],
        "note": "Nothing you hide is stored on the server, so no pictures, texts or messages are included.",
    }
    resp = jsonify(data)
    resp.headers["Content-Disposition"] = 'attachment; filename="stego-studio-export.json"'
    return resp


@app.delete("/api/me")
@login_required
def delete_me():
    """Delete the account and everything stored for it. Needs the password."""
    d = request.get_json(silent=True) or request.form
    u = current_user()
    if not check_password_hash(u["password_hash"], d.get("password") or ""):
        return fail("Wrong password.", "password", 401)
    uid = u["id"]
    for g in db.all_("SELECT * FROM user_gallery WHERE user_id=?", uid):
        _unlink_quiet(USER_GALLERY / f"{g['file']}.png")
        _unlink_quiet(USER_GALLERY / f"{g['file']}.thumb.jpg")
    db.run("DELETE FROM user_gallery WHERE user_id=?", uid)
    if u["avatar"]:
        _unlink_quiet(AVATARS / u["avatar"])
    db.run("DELETE FROM users WHERE id=?", uid)  # automatic inbox records cascade via SQLite foreign keys
    session.clear()
    return jsonify(ok=True)


@app.get("/avatars/<int:uid>")
@login_required
def avatar(uid):
    u = db.one("SELECT avatar FROM users WHERE id=?", uid)
    if not u or not u["avatar"]:
        abort(404)
    return send_file(AVATARS / u["avatar"], mimetype="image/png", max_age=3600)


# ---------------------------------------------------------------- gallery

def _own_gallery_row(gid: str, uid: int) -> dict | None:
    """User-added pictures have ids like 'u12'; built-in ones are plain numbers."""
    if not (isinstance(gid, str) and gid.startswith("u") and gid[1:].isdigit()):
        return None
    return db.one("SELECT * FROM user_gallery WHERE id=? AND user_id=?", int(gid[1:]), uid)


@lru_cache(maxsize=128)
def _gallery_capacity(path, modified_ns, size):
    data = Path(path).read_bytes()
    return {"locked": img.capacity(data, "PNG", encrypted=True).max_message_bytes,
            "unlocked": img.capacity(data, "PNG", encrypted=False).max_message_bytes,
            "jpeg_locked": img.capacity(data, "JPEG", encrypted=True, max_side=img.MESSENGER_MAX_SIDE).max_message_bytes}


def _with_gallery_capacity(item, path):
    try:
        stat = path.stat()
        item["png_capacity"] = _gallery_capacity(str(path), stat.st_mtime_ns, stat.st_size)
    except (OSError, img.StegoError):
        item["png_capacity"] = None
    return item


def _gallery_items(uid: int) -> list[dict]:
    items = [{"id": str(g["id"]), "name": g["name"], "width": g["width"], "height": g["height"], "own": False,
              "url": f"/gallery/{g['id']}/preview", "thumb_url": f"/gallery/{g['id']}/thumb"} for g in gallery_index()]
    for r in db.all_("SELECT * FROM user_gallery WHERE user_id=? ORDER BY created, id", uid):
        items.append({"id": f"u{r['id']}", "name": r["name"], "width": r["width"], "height": r["height"], "own": True,
                      "url": f"/gallery/u{r['id']}", "thumb_url": f"/gallery/u{r['id']}/thumb"})
    for item in items:
        if item["own"]:
            row = _own_gallery_row(item["id"], uid)
            path = USER_GALLERY / f"{row['file']}.png"
        else:
            path = GALLERY_DIR / gallery_item(item["id"])["file"]
        _with_gallery_capacity(item, path)
    return items


@app.get("/api/gallery")
@login_required
def gallery():
    return jsonify(ok=True, items=_gallery_items(session["uid"]), limit=USER_GALLERY_MAX)


@app.post("/api/gallery")
@login_required
def gallery_add():
    """Add a picture to the user's own gallery, kept until they remove it."""
    uid = session["uid"]
    if db.one("SELECT COUNT(*) n FROM user_gallery WHERE user_id=?", uid)["n"] >= USER_GALLERY_MAX:
        return fail(f"Your gallery is full ({USER_GALLERY_MAX} pictures). Remove one first.")
    data = _upload("image")
    if data is None:
        return fail("Choose a picture.")
    try:
        im = Image.open(io.BytesIO(data))
        im = ImageOps.exif_transpose(im)
        im.load()
    except (UnidentifiedImageError, OSError):
        return fail("That file is not an image we can read.")
    if im.width * im.height > img.MAX_PIXELS or max(im.size) > 12000:
        return fail("That picture is too large. Use one under 25 megapixels.")
    im = im.convert("RGBA" if "A" in im.getbands() else "RGB")
    base = uuid.uuid4().hex
    im.save(USER_GALLERY / f"{base}.png", optimize=True)
    thumb = Image.new("RGB", im.size, "white")
    thumb.paste(im, mask=im.getchannel("A") if im.mode == "RGBA" else None)
    thumb.thumbnail((320, 320))
    thumb.save(USER_GALLERY / f"{base}.thumb.jpg", quality=82)
    name = re.sub(r"[_\-]+", " ", Path(request.files["image"].filename).stem).strip()[:40] or "My picture"
    gid = db.run("INSERT INTO user_gallery(user_id,name,file,width,height) VALUES (?,?,?,?,?)", uid, name, base, im.width, im.height)
    item = next(i for i in _gallery_items(uid) if i["id"] == f"u{gid}")
    return jsonify(ok=True, item=item)


@app.delete("/api/gallery/<gid>")
@login_required
def gallery_remove(gid):
    r = _own_gallery_row(gid, session["uid"])
    if not r:
        return fail("Only pictures you added can be removed.", "not_found", 404)
    db.run("DELETE FROM user_gallery WHERE id=?", r["id"])
    _unlink_quiet(USER_GALLERY / f"{r['file']}.png")
    _unlink_quiet(USER_GALLERY / f"{r['file']}.thumb.jpg")
    return jsonify(ok=True)


@app.get("/gallery/<gid>")
@login_required
def gallery_file(gid):
    r = _own_gallery_row(gid, session["uid"])
    if not r:
        abort(404)
    return send_file(USER_GALLERY / f"{r['file']}.png", mimetype="image/png", max_age=3600)


@app.get("/gallery/<gid>/thumb")
@login_required
def gallery_thumb(gid):
    r = _own_gallery_row(gid, session["uid"])
    if r:
        return send_file(USER_GALLERY / f"{r['file']}.thumb.jpg", mimetype="image/jpeg", max_age=3600)
    g = _builtin(gid)
    if not g:
        abort(404)
    return _private_image((GALLERY_DIR / g["thumb"]).read_bytes(), "image/png")


# ---- The 10 built-in pictures are PUBLIC knowledge: anyone with the repository has them. If the full-size
# original could be downloaded, anybody holding a stego picture made from one could subtract the original and see
# exactly which values changed, which defeats the hiding. So the originals are never sent to a browser: the website
# only gets a small lossy preview (nothing to compare against, pixel by pixel) and a small thumbnail, both only to
# signed-in users, and the server does the exact comparison itself (/api/image/changes).
PREVIEW_SIDE = 640


def _builtin(gid) -> dict | None:
    """A built-in gallery entry from a plain number like "3" (user pictures are "u12")."""
    return gallery_item(gid) if isinstance(gid, str) and gid.isdigit() else None


def _private_image(data: bytes, mime: str):
    resp = make_response(data)
    resp.headers["Content-Type"] = mime
    resp.headers["Content-Disposition"] = "inline"          # shown in the page, never offered as a download
    resp.headers["Cache-Control"] = "private, no-store"     # not left behind in the browser's cache folder
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


@lru_cache(maxsize=32)
def _builtin_preview(file: str) -> bytes:
    with Image.open(GALLERY_DIR / file) as im:
        im = im.convert("RGB")
        im.thumbnail((PREVIEW_SIDE, PREVIEW_SIDE), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=72)
        return buf.getvalue()


@app.get("/gallery/<gid>/preview")
@login_required
def gallery_preview(gid):
    g = _builtin(gid)
    if not g:
        abort(404)
    return _private_image(_builtin_preview(g["file"]), "image/jpeg")


@app.before_request
def _no_public_originals():
    # The static folder would otherwise hand out the full-size originals (and thumbnails) to anyone, signed in or not.
    if request.path.startswith("/static/gallery"):
        abort(404)


@app.post("/api/image/changes")
@login_required
def image_changes():
    """Map of every pixel that differs between a built-in gallery picture and a result made from it.

    The browser cannot do this itself any more (it never receives the exact original). The map is a picture:
    dark background, a bright dot where a value changed. "dot" widens each dot so it stays visible when the
    picture is shown smaller than its real size.
    """
    g = _builtin(request.form.get("gallery", ""))
    result = _upload("result")
    if not g or result is None:
        return fail("Nothing to compare.")
    key = f"changes:{session['uid']}"
    if attempts.wait({key: 30}):
        return fail("Too many comparisons. Try again in a few minutes.", "slow_down", 429)
    attempts.fail(key)
    try:
        dot = max(1, min(8, int(request.form.get("dot", 1))))
    except ValueError:
        dot = 1
    try:
        with Image.open(GALLERY_DIR / g["file"]) as a, Image.open(io.BytesIO(result)) as b:
            a, b = np.asarray(a.convert("RGB")), np.asarray(b.convert("RGB"))
    except (UnidentifiedImageError, OSError):
        return fail("That file is not an image we can read.")
    if a.shape != b.shape:
        return fail("Cannot compare pixel by pixel: the picture was resized (WhatsApp-safe mode) or turned.", "size")
    changed = (a != b).any(axis=2)
    n, total = int(changed.sum()), int(changed.size)
    if n > total * 0.3:
        # A real result differs in a small part of the picture. Refusing anything else stops this from being used
        # as a "does this pixel equal the original?" oracle with made-up pictures.
        return fail("That picture does not look like a result made from this gallery picture.")
    shown = changed
    if dot > 1:
        shown = np.zeros_like(changed)
        h, w = changed.shape
        for dy in range(dot):
            for dx in range(dot):
                shown[:h - dy, :w - dx] |= changed[dy:, dx:]
    out = np.empty((*changed.shape, 3), np.uint8)
    out[:] = (11, 18, 32)
    out[shown] = (94, 234, 212)
    buf = io.BytesIO()
    Image.fromarray(out).save(buf, "PNG", optimize=False)
    resp = jsonify(ok=True, changed=n, total=total, png="data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii"))
    resp.headers["Cache-Control"] = "no-store"
    return resp


def _cover_bytes(n: str = ""):
    """Cover image for Hide (and the Learn labs): a built-in picture, one of the user's own, or an upload.

    n="2" reads the second picture of a split hide (fields gallery2 / image2).
    """
    gid = request.form.get("gallery" + n)
    if gid:
        own = _own_gallery_row(gid, session["uid"])
        if own:
            return (USER_GALLERY / f"{own['file']}.png").read_bytes(), None
        g = gallery_item(gid)
        if not g:
            return None, None
        return (GALLERY_DIR / g["file"]).read_bytes(), int(gid)
    return _upload("image" + n), None


def _extra_covers():
    """Pictures added after the first to spread a long message: fields gallery_m<i> / image_m<i>, i < more_count.

    Returns [(bytes, stem)], or None when one of them is missing.
    """
    try:
        n = max(0, min(int(request.form.get("more_count", 0)), extras.MAX_PICTURES - 1))
    except ValueError:
        n = 0
    out = []
    for i in range(n):
        cover, _ = _cover_bytes(f"_m{i}")
        if cover is None:
            return None
        out.append((cover, _cover_stem(f"_m{i}")))
    return out


def _part(name: str, cover: bytes, result, ext: str, cover_index: int) -> dict:
    """One output picture of a split or spread hide, with its own "did it change?" numbers."""
    part = {"name": name, "data": extras.png_data_uri(result.image, MIMES[ext]), "cover": cover_index,
            "used": result.message_bytes, "capacity": result.capacity_bytes, "psnr": None, "changed": None}
    try:
        q = img.measure(cover, result.image)
        part.update(psnr=None if q.psnr_db is None else round(q.psnr_db, 1), changed=q.changed_rgb_fraction)
    except img.StegoError:
        pass
    return part


def _cover_stem(n: str = "") -> str:
    """A safe file-name stem for the result: the gallery picture's name or the uploaded file's name."""
    gid = request.form.get("gallery" + n)
    if gid:
        own = _own_gallery_row(gid, session["uid"])
        stem = own["name"] if own else (gallery_item(gid) or {}).get("name", "picture")
    else:
        stem = Path(request.files["image" + n].filename).stem
    return re.sub(r"[^\w\-]+", "-", stem).strip("-")[:40] or "picture"


def _file_names(stems: list[str], ext: str) -> list[str]:
    """Download names that look like ordinary photos: no "stego" or any other giveaway.

    Two results from pictures with the same name get -2, -3 ... so they never overwrite each other.
    """
    seen: dict[str, int] = {}
    out = []
    for stem in stems:
        seen[stem] = seen.get(stem, 0) + 1
        out.append(f"{stem}.{ext}" if seen[stem] == 1 else f"{stem}-{seen[stem]}.{ext}")
    return out


def _will_shrink(cover: bytes, fmt: str) -> bool:
    """True when this output type shrinks the picture (WhatsApp-safe JPEG of a picture bigger than the chat-app size)."""
    side = _side(fmt)
    try:
        with Image.open(io.BytesIO(cover)) as im:
            return bool(side and max(im.size) > side)
    except (UnidentifiedImageError, OSError):
        return False


@app.post("/api/image/preview")
@login_required
def image_preview():
    """A browser-friendly copy of an UPLOADED picture the browser cannot show itself (iPhone HEIC, MPO, 16-bit PNG...).

    Gallery pictures are never served this way: they are shown through /gallery/<id>/preview only.
    """
    cover = _upload("image")
    if cover is None:
        return fail("Choose a picture first.")
    im, _, _ = img._load(cover)
    im.thumbnail((1400, 1400))
    buf = io.BytesIO()
    if im.mode == "RGBA":
        im.save(buf, "PNG")
        mime = "image/png"
    else:
        im.save(buf, "JPEG", quality=88)
        mime = "image/jpeg"
    resp = send_file(io.BytesIO(buf.getvalue()), mimetype=mime)
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.post("/api/image/capacity")
@login_required
def image_capacity():
    cover, _ = _cover_bytes()
    if cover is None:
        return fail("Choose a picture first.")
    fmt = request.form.get("format", "PNG").upper()
    if fmt not in FORMATS:
        return fail("Unknown image type.")
    cap = img.capacity(cover, fmt, encrypted=request.form.get("encrypted") == "1", max_side=_side(fmt))
    return jsonify(ok=True, max_message_bytes=cap.max_message_bytes, can_embed=cap.can_embed,
                   width=cap.width, height=cap.height, resized=_will_shrink(cover, fmt))


GENERATE_LIMIT = 12   # new pictures per account in TRY_WINDOW: each one can cost a call to an outside service


@app.get("/api/image/generate/options")
@login_required
def generate_options():
    """Sizes (with what each can hide), capacity choices and which engine makes the pictures."""
    return jsonify(ok=True, **imagegen.options())


@app.post("/api/image/generate")
@login_required
def generate_image():
    """Make a new cover picture. Returns the PNG; nothing is stored on the server.

    Fields: size (an id from the options), prompt (optional: empty means a random picture), capacity (optional id:
    the size must be able to hide at least that much).
    """
    size = imagegen.size_by_id(request.form.get("size", ""))
    if not size:
        return fail("Choose a picture size.")
    cap = request.form.get("capacity", "")
    if cap:
        choice = imagegen.capacity_by_id(cap)
        if not choice:
            return fail("Choose how much you want to hide.")
        need = choice[2]
        have = imagegen.capacities(size[2], size[3])["png"]
        if need is not None and have < need:
            return fail(f"A {size[1].lower()} picture holds about {have:,} bytes, less than \u201c{choice[1].lower()}\u201d needs. Choose a bigger size.")
    key = f"generate:{session['uid']}"
    if attempts.wait({key: GENERATE_LIMIT}):
        return fail("You made a lot of pictures in a short time. Try again in a few minutes.", "slow_down", 429)
    attempts.fail(key)
    try:
        made = imagegen.generate(request.form.get("prompt", ""), size[2], size[3])
    except imagegen.Busy as exc:
        return fail(str(exc), "ai_busy", 429)
    resp = send_file(io.BytesIO(made.png), mimetype="image/png")
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Image-Engine"] = made.engine
    resp.headers["X-Image-Prompt"] = urllib.parse.quote(made.prompt)
    resp.headers["X-Image-Note"] = urllib.parse.quote(made.note)
    resp.headers["Access-Control-Expose-Headers"] = "X-Image-Engine, X-Image-Prompt, X-Image-Note"
    return resp


# ---------------------------------------------------------------- optional automatic symmetric-key delivery
# A small KDC-inspired demo, NOT full Kerberos. The server is trusted with keys.
# The existing algorithms still derive their AES key (and image placement route)
# from a password via scrypt. Here that "password" is a fresh random 256-bit
# shared secret, generated by the server and never displayed to users.
# Neither the sender nor receiver sees that secret; both operations run server-side.
AUTO_MAX_MESSAGES = 100       # per recipient; prevents unbounded inbox growth
AUTO_MAX_IMAGE = 12 * 1024 * 1024  # avoid filling a demo SQLite database


def _vault_key():
    # Domain-separated from Flask session signing, stored under data/secret.key.
    # Keep secret.key private and BACK IT UP: losing it makes old messages unreadable.
    return hashlib.sha256(b"Stego Studio auto-vault v1\x00" + app.secret_key).digest()


def _auto_aad(mid, sender_id, recipient_id, carrier):
    return f"auto-v1:{mid}:{sender_id}:{recipient_id}:{carrier}".encode("ascii")


def _carrier_digest(carrier, payload):
    # The fingerprint is a lookup identifier, never a password. For text, hash
    # the actual hidden packet so visible whitespace changes need not matter.
    # For images, use the public validated header, not metadata or file bytes.
    if carrier == "text":
        payload = txt.read_packet(payload.decode("utf-8"))[2]
    else:
        payload = img.automatic_key_identifier(payload)
    return hashlib.sha256(carrier.encode("ascii") + b"\x00" + payload).digest()


def _find_automatic(carrier, payload):
    try:
        digest = _carrier_digest(carrier, payload)
    except (txt.TextStegoError, img.StegoError, UnicodeError):
        return None
    uid = session["uid"]
    row = db.one("SELECT * FROM automatic_messages WHERE recipient_id=? AND carrier=? AND carrier_digest=?", uid, carrier, digest)
    if row:
        return row
    # Older inbox entries have no fingerprint. Search only the current user's
    # legacy rows, then cache their fingerprint without changing the carrier.
    for old in db.all_("SELECT * FROM automatic_messages WHERE recipient_id=? AND carrier=? AND carrier_digest IS NULL", uid, carrier):
        try:
            old_digest = _carrier_digest(carrier, old["stego_payload"])
        except (txt.TextStegoError, img.StegoError, UnicodeError):
            continue
        db.run("UPDATE automatic_messages SET carrier_digest=? WHERE id=? AND recipient_id=?", old_digest, old["id"], uid)
        if secrets.compare_digest(old_digest, digest):
            return old
    return None


def _save_automatic(recipient, carrier, password, payload, filename, mime, external_only=False):
    # External registrations do not consume the inbox quota.
    if external_only and db.one("SELECT COUNT(*) AS n FROM automatic_messages WHERE sender_id=? AND external_only=1", session["uid"])["n"] >= 10000:
        return None, "Automatic external key limit reached. Use manual password mode."
    if not external_only and db.one("SELECT COUNT(*) AS n FROM automatic_messages WHERE recipient_id=? AND external_only=0", recipient["id"])["n"] >= AUTO_MAX_MESSAGES:
        return None, "Receiver inbox is full. Ask them to delete old messages."
    if not external_only and carrier == "image" and len(payload) > AUTO_MAX_IMAGE:
        return None, "Image is too large for automatic delivery (12 MB). Use password mode or a smaller image."
    mid = uuid.uuid4().hex
    nonce = secrets.token_bytes(12)
    aad = _auto_aad(mid, session["uid"], recipient["id"], carrier)
    key_box = nonce + AESGCM(_vault_key()).encrypt(nonce, password.encode("ascii"), aad)
    digest = _carrier_digest(carrier, payload)
    db.run("INSERT INTO automatic_messages(id,sender_id,recipient_id,carrier,key_box,stego_payload,file_name,mime,carrier_digest,external_only) VALUES (?,?,?,?,?,?,?,?,?,?)",
           mid, session["uid"], recipient["id"], carrier, key_box, b"" if external_only else payload, filename, mime, digest, int(external_only))
    return mid, None


def _save_automatic_best(recipient, carrier, password, payload, filename, mime, external_only=False):
    """Save with an inbox copy; if the inbox is full or the picture too big, still protect it for sending outside the app."""
    mid, error = _save_automatic(recipient, carrier, password, payload, filename, mime, external_only)
    if error and not external_only:
        mid, error = _save_automatic(recipient, carrier, password, payload, filename, mime, True)
    return mid, error


def _in_inbox(mid):
    return bool(mid and db.one("SELECT 1 AS x FROM automatic_messages WHERE id=? AND external_only=0", mid))


def _auto_password(row):
    aad = _auto_aad(row["id"], row["sender_id"], row["recipient_id"], row["carrier"])
    try:
        return AESGCM(_vault_key()).decrypt(row["key_box"][:12], row["key_box"][12:], aad).decode("ascii")
    except (InvalidTag, UnicodeError, ValueError):
        raise RuntimeError("Stored automatic key cannot be unlocked. Check server key backup.") from None


def _own_auto(mid):
    if not isinstance(mid, str) or not re.fullmatch(r"[a-f0-9]{32}", mid):
        return None
    return db.one("SELECT * FROM automatic_messages WHERE id=? AND recipient_id=? AND external_only=0", mid, session["uid"])


@app.get("/api/auto/inbox")
@login_required
def auto_inbox():
    rows = db.all_("""SELECT m.id,m.carrier,m.file_name,m.created,m.seen,
                          u.first_name,u.last_name,u.handle
                   FROM automatic_messages m JOIN users u ON u.id=m.sender_id
                   WHERE m.recipient_id=? AND m.external_only=0 ORDER BY m.created DESC,m.rowid DESC LIMIT 100""", session["uid"])
    out = jsonify(ok=True, messages=[{
        "id": r["id"], "carrier": r["carrier"], "file_name": r["file_name"],
        "created": r["created"], "sender": (r["first_name"] + " " + r["last_name"]).strip(),
        "sender_email": r["handle"], "new": not r["seen"]
    } for r in rows])
    db.run("UPDATE automatic_messages SET seen=1 WHERE recipient_id=? AND external_only=0 AND seen=0", session["uid"])
    return out


@app.get("/api/auto/sent")
@login_required
def auto_sent():
    """What the signed-in user protected for someone else and still has a copy of (so it can be downloaded again)."""
    rows = db.all_("""SELECT m.id,m.carrier,m.file_name,m.created,u.first_name,u.last_name,u.handle
                   FROM automatic_messages m JOIN users u ON u.id=m.recipient_id
                   WHERE m.sender_id=? AND m.external_only=0 ORDER BY m.created DESC,m.rowid DESC LIMIT 100""", session["uid"])
    return jsonify(ok=True, messages=[{
        "id": r["id"], "carrier": r["carrier"], "file_name": r["file_name"], "created": r["created"],
        "recipient": (r["first_name"] + " " + r["last_name"]).strip(), "recipient_email": r["handle"]
    } for r in rows])


@app.get("/api/auto/sent/<mid>")
@login_required
def auto_sent_download(mid):
    """The sender downloads their own result again. It can only be revealed by the receiver, not by the sender."""
    if not re.fullmatch(r"[a-f0-9]{32}", mid):
        return fail("Message not found.", "forbidden", 403)
    row = db.one("SELECT * FROM automatic_messages WHERE id=? AND sender_id=? AND external_only=0", mid, session["uid"])
    if not row:
        return fail("Message not found.", "forbidden", 403)
    if row["carrier"] == "text":
        response = jsonify(ok=True, id=mid, carrier="text", text=row["stego_payload"].decode("utf-8"))
    else:
        response = send_file(io.BytesIO(row["stego_payload"]), mimetype=row["mime"], as_attachment=True,
                             download_name=row["file_name"])
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.delete("/api/auto/sent/<mid>")
@login_required
def auto_sent_delete(mid):
    """The sender removes their copy (and the receiver's inbox copy) of a message."""
    if not re.fullmatch(r"[a-f0-9]{32}", mid):
        return fail("Message not found.", "forbidden", 403)
    if not db.one("SELECT 1 AS x FROM automatic_messages WHERE id=? AND sender_id=? AND external_only=0", mid, session["uid"]):
        return fail("Message not found.", "forbidden", 403)
    db.run("DELETE FROM automatic_messages WHERE id=? AND sender_id=?", mid, session["uid"])
    return jsonify(ok=True)


@app.get("/api/auto/<mid>")
@login_required
def auto_open(mid):
    row = _own_auto(mid)
    if not row:
        return fail("Message not found or you are not the receiver.", "forbidden", 403)
    if row["carrier"] == "text":
        response = jsonify(ok=True, id=mid, carrier="text", text=row["stego_payload"].decode("utf-8"))
    else:
        response = send_file(io.BytesIO(row["stego_payload"]), mimetype=row["mime"],
                             as_attachment=request.args.get("download") == "1", download_name=row["file_name"])
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.delete("/api/auto/<mid>")
@login_required
def auto_delete(mid):
    if not _own_auto(mid):
        return fail("Message not found or you are not the receiver.", "forbidden", 403)
    db.run("DELETE FROM automatic_messages WHERE id=? AND recipient_id=?", mid, session["uid"])
    return jsonify(ok=True)


# ---------------------------------------------------------------- chat between registered accounts
CHAT_MAX = 2000               # characters per message
CHAT_PER_MINUTE = 30          # messages one account can send per minute


def _chat_peer(uid):
    peer = db.one("SELECT * FROM users WHERE id=?", uid)
    return peer if peer and peer["id"] != session["uid"] and email_verified(peer) else None


def _chat_json(r):
    return {"id": r["id"], "mine": r["sender_id"] == session["uid"], "body": r["body"], "created": r["created"]}


@app.get("/api/people")
@login_required
def people_search():
    """Find a registered account to chat with or protect a message for (3+ characters, so the list cannot be browsed)."""
    q = (request.args.get("q") or "").strip().lower()
    if len(q) < 3:
        return jsonify(ok=True, people=[])
    like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    rows = db.all_("""SELECT * FROM users WHERE id<>? AND verified=1 AND (?=0 OR email_confirmed=1)
                   AND (lower(handle) LIKE ? ESCAPE '\\' OR lower(first_name||' '||last_name) LIKE ? ESCAPE '\\')
                   ORDER BY first_name,last_name LIMIT 8""", session["uid"], int(VERIFY_EMAIL), like, like)
    return jsonify(ok=True, people=[public_user(u) for u in rows])


@app.get("/api/chat/threads")
@login_required
def chat_threads():
    me = session["uid"]
    rows = db.all_("""SELECT u.*, m.body AS last_body, m.created AS last_at, m.sender_id AS last_from,
                          (SELECT COUNT(*) FROM chat_messages x WHERE x.sender_id=u.id AND x.recipient_id=? AND x.read=0) AS unread
                   FROM users u JOIN chat_messages m ON m.id=(
                        SELECT MAX(id) FROM chat_messages
                        WHERE (sender_id=? AND recipient_id=u.id) OR (sender_id=u.id AND recipient_id=?))
                   ORDER BY m.id DESC LIMIT 100""", me, me, me)
    return jsonify(ok=True, threads=[{
        "user": public_user(r), "last": r["last_body"][:120], "last_at": r["last_at"],
        "last_mine": r["last_from"] == me, "unread": r["unread"]} for r in rows])


@app.get("/api/chat/unread")
@login_required
def chat_unread():
    n = db.one("SELECT COUNT(*) AS n FROM chat_messages WHERE recipient_id=? AND read=0", session["uid"])["n"]
    inbox = db.one("SELECT COUNT(*) AS n FROM automatic_messages WHERE recipient_id=? AND external_only=0 AND seen=0", session["uid"])["n"]
    return jsonify(ok=True, chat=n, inbox=inbox)


@app.get("/api/chat/<int:uid>")
@login_required
def chat_history(uid):
    peer = db.one("SELECT * FROM users WHERE id=?", uid)
    if not peer or peer["id"] == session["uid"]:
        return fail("Person not found.", "notfound", 404)
    me = session["uid"]
    after = request.args.get("after", type=int) or 0
    rows = db.all_("""SELECT * FROM (SELECT * FROM chat_messages
                      WHERE id>? AND ((sender_id=? AND recipient_id=?) OR (sender_id=? AND recipient_id=?))
                      ORDER BY id DESC LIMIT 200) ORDER BY id""", after, me, uid, uid, me)
    db.run("UPDATE chat_messages SET read=1 WHERE sender_id=? AND recipient_id=? AND read=0", uid, me)
    return jsonify(ok=True, user=public_user(peer), messages=[_chat_json(r) for r in rows])


@app.post("/api/chat/<int:uid>")
@login_required
def chat_send(uid):
    peer = _chat_peer(uid)
    if not peer:
        return fail("Choose a registered, verified account to chat with.", "notfound", 404)
    body = ((request.get_json(silent=True) or {}).get("body") or "").strip()
    if not body:
        return fail("Write a message first.")
    if len(body) > CHAT_MAX:
        return fail(f"Keep messages under {CHAT_MAX} characters.")
    recent = db.one("SELECT COUNT(*) AS n FROM chat_messages WHERE sender_id=? AND created>=datetime('now','-1 minute')", session["uid"])["n"]
    if recent >= CHAT_PER_MINUTE:
        return fail("You are sending too fast. Wait a moment.", "rate", 429)
    mid = db.run("INSERT INTO chat_messages(sender_id,recipient_id,body) VALUES (?,?,?)", session["uid"], uid, body)
    return jsonify(ok=True, message=_chat_json(db.one("SELECT * FROM chat_messages WHERE id=?", mid)))


# ---------------------------------------------------------------- hide / reveal

@app.post("/api/hide")
@login_required
def hide_secret():
    """Hide a message and return its result. Automatic delivery also saves it to the receiver's inbox.

    Image: returns the stego picture as a download. Text: returns {ok, text}.
    Split (image only, split=1): returns {ok, split, parts:[{name, data}], ...}: two pictures that each hold half.
    """
    message = request.form.get("message", "")
    if not message.strip():
        return fail("Write the secret message.")
    if request.form.get("carrier") not in ("image", "text"):
        return fail("Choose text or image.")
    # Manual mode is unchanged. Automatic mode issues a fresh high-entropy
    # per-message secret and encrypts/delivers the stego payload to one inbox.
    automatic = request.form.get("automatic") == "1"
    external_only = automatic and request.form.get("external_only") == "1"
    recipient = None
    password = None
    if automatic:
        if request.form.get("lock", "1") == "0" or _password():
            return fail("Automatic delivery cannot be combined with manual password settings.")
        recipient = _user_by_handle(request.form.get("recipient"))
        if not email_verified(recipient):
            return fail("Choose an existing verified receiver email. They must finish registration first.")
        # This random token is NOT the account password and is never shown.
        password = secrets.token_urlsafe(32)
    elif request.form.get("lock", "1") != "0":
        password = _password()
        if password is None:
            return fail("Enter a password.")
        if len(password) < MIN_PASSWORD:
            return fail(f"Use a password of at least {MIN_PASSWORD} characters.")
    if request.form.get("carrier") == "text":
        cover = request.form.get("cover", "")
        if not cover.strip():
            return fail("Write the visible text.")
        stego_text = txt.hide(cover, message, password)
        mid = None
        if automatic:
            mid, error = _save_automatic_best(recipient, "text", password, stego_text.encode("utf-8"),
                                              "text.txt", "text/plain; charset=utf-8", external_only)
            if error:
                return fail(error)
        return jsonify(ok=True, text=stego_text,
                       auto_message_id=mid, auto_recipient=recipient["handle"] if automatic else None,
                       auto_inbox=_in_inbox(mid))

    fmt = request.form.get("format", "PNG").upper()
    if fmt not in FORMATS:
        return fail("Unknown image type.")
    cover, _ = _cover_bytes()
    if cover is None:
        return fail("Choose a picture from the gallery or upload one.")
    stem = _cover_stem()
    ext = FORMATS[fmt]

    if request.form.get("split") == "1":
        # Two pictures, each holding one random-looking half; only both together give the message.
        cover2, _ = _cover_bytes("2")
        if cover2 is None:
            return fail("Choose the second picture.")
        names = _file_names([stem, _cover_stem("2")], ext)
        shares = extras.split_secret(message.encode("utf-8"))
        results = [img.embed(c, share, password=password, output_format=fmt, max_side=_side(fmt)) for c, share in zip((cover, cover2), shares)]
        mid = None
        if automatic:
            mid, error = _protect_parts(recipient, password, [{"bytes": r.image, "name": n, "mime": MIMES[ext]} for n, r in zip(names, results)])
            if error:
                return fail(error)
        return jsonify(ok=True, split=True,
                       parts=[_part(name, c, r, ext, i)
                              for i, (name, c, r) in enumerate(zip(names, (cover, cover2), results))],
                       auto_message_id=mid, auto_recipient=recipient["handle"] if automatic else None)

    more = _extra_covers()
    if more is None:
        return fail("One of the added pictures is missing. Choose it again.")
    if more:
        data = message.encode("utf-8")
        covers = [(cover, stem)] + more
        room = [img.capacity(c, fmt, encrypted=password is not None, max_side=_side(fmt)).max_message_bytes for c, _ in covers]
        if len(data) > room[0]:          # one picture is not enough: cut the message into pieces
            pieces = extras.chain_pieces(data, room)
            if pieces is None:
                return fail("Still too long. Add another picture.")
            names = _file_names([covers[i][1] for i, _ in pieces], ext)
            made = [(covers[i], img.embed(covers[i][0], piece, password=password, output_format=fmt, max_side=_side(fmt))) for i, piece in pieces]
            mid = None
            if automatic:
                mid, error = _protect_parts(recipient, password, [{"bytes": r.image, "name": n, "mime": MIMES[ext]} for n, (_, r) in zip(names, made)])
                if error:
                    return fail(error)
            return jsonify(ok=True, chain=True,
                           parts=[_part(name, covers[i][0], r, ext, i)
                                  for name, ((i, _), (_, r)) in zip(names, zip(pieces, made))],
                           auto_message_id=mid, auto_recipient=recipient["handle"] if automatic else None)

    result = img.embed(cover, message, password=password, output_format=fmt, max_side=_side(fmt))
    mid = None
    if automatic:
        mid, error = _save_automatic_best(recipient, "image", password, result.image,
                                          f"{stem}.{ext}", MIMES[ext], external_only)
        if error:
            return fail(error)
    resp = send_file(io.BytesIO(result.image), mimetype=MIMES[ext], as_attachment=True,
                     download_name=f"{stem}.{ext}")
    # "Did it change?" proof for the result panel: how different the picture is from the original.
    try:
        q = img.measure(cover, result.image)
        resp.headers["X-Stego-Psnr"] = "inf" if q.psnr_db is None else f"{q.psnr_db:.1f}"
        resp.headers["X-Stego-Changed"] = f"{q.changed_rgb_fraction:.6f}"
    except img.StegoError:
        pass   # e.g. the picture was turned by its camera tag, so sizes differ: the result is still fine
    resp.headers["X-Stego-Used"] = f"{result.message_bytes}/{result.capacity_bytes}"
    if mid:
        resp.headers["X-Stego-Auto-Id"] = mid
        resp.headers["X-Stego-Recipient"] = recipient["handle"]
        resp.headers["X-Stego-Inbox"] = "1" if _in_inbox(mid) else "0"
    return resp


def _protect_parts(recipient, password, parts) -> tuple[str | None, str | None]:
    """Automatic mode with several pictures: each picture gets its own fingerprint, all with the same secret,
    so the receiver can start from any of them. Returns (id of the first record, error)."""
    first = None
    for part in parts:
        mid, error = _save_automatic(recipient, "image", password, part["bytes"], part["name"], part["mime"], True)
        if error:
            return None, error
        first = first or mid
    return first, None


def _image_format(data: bytes) -> str | None:
    try:
        fmt = (Image.open(io.BytesIO(data)).format or "PNG").upper()
    except (UnidentifiedImageError, OSError):
        return None
    return "JPEG" if fmt in ("JPEG", "MPO") else fmt


def _no_message_help(data: bytes) -> str:
    """Why a picture holds no message, in words the receiver can act on."""
    start = "No hidden message was found in this picture."
    if _image_format(data) == "JPEG":
        return (start + " If it reached you through WhatsApp, Instagram or a similar app as a normal photo, that app turned it into a "
                "JPEG, which erases messages hidden as PNG or BMP. Ask the sender to hide it again with the "
                "\u201cJPEG \u00b7 WhatsApp-safe\u201d option, or to send the PNG as a file (in WhatsApp: attach it as a Document). "
                "Also check that it is the right picture and was not cropped, resized or screenshotted.")
    return (start + " Check that it is the right picture and that it was not cropped, resized, filtered or re-saved by another app. "
            "A picture hidden as PNG or BMP must be sent as a file, not as a photo.")


@app.post("/api/reveal")
@login_required
def reveal_secret():
    """Read the hidden message from an uploaded picture (or two halves) or pasted text.

    The password is optional: a message hidden without one opens without one,
    and a locked message without a password just answers "needs its password".
    Wrong passwords are counted: after TRY_LIMIT in TRY_WINDOW the account is asked to wait.
    """
    auto_id = request.form.get("auto_message_id")
    auto_row = None
    password = _password()
    carrier = request.form.get("carrier")
    if carrier not in ("text", "image"):
        return fail("Choose text or image.")
    supplied = request.form.get("text", "") if carrier == "text" else _upload("image")
    others = [] if carrier == "text" else [b for b in [_upload("image2")] + [f.read() for f in request.files.getlist("more") if f.filename] if b]
    if len(others) >= extras.MAX_PICTURES:
        return fail("Too many pictures.")
    if not auto_id and password is None and supplied:
        # Automatic protection: any one picture of a split/spread message unlocks the secret for all of them.
        for picture in [supplied.encode("utf-8") if carrier == "text" else supplied] + others:
            auto_row = _find_automatic(carrier, picture)
            if auto_row:
                password = _auto_password(auto_row)
                break
    if auto_id:
        auto_row = _own_auto(auto_id)
        if not auto_row:
            return fail("Message not found or you are not the receiver.", "forbidden", 403)
        if request.form.get("carrier") != auto_row["carrier"]:
            return fail("Selected inbox message has a different carrier type.")
        if password:
            return fail("Do not enter a password for an automatic inbox message.")
        if others:
            return fail("An inbox message contains only one carrier.")
        if supplied:
            payload = supplied.encode("utf-8") if carrier == "text" else supplied
            try:
                matches = secrets.compare_digest(_carrier_digest(carrier, payload), _carrier_digest(carrier, auto_row["stego_payload"]))
            except (txt.TextStegoError, img.StegoError):
                matches = False
            if not matches:
                return fail("The selected inbox message does not match the supplied carrier.")
        password = _auto_password(auto_row)
    mine = f"reveal:{session['uid']}"
    keys = {mine: TRY_LIMIT, f"reveal-ip:{_ip()}": TRY_LIMIT_IP}
    if (blocked := _too_many(keys)):
        return blocked
    fmt = None
    try:
        if request.form.get("carrier") == "text":
            text = supplied or (auto_row["stego_payload"].decode("utf-8") if auto_id else "")
            if not text.strip():
                return fail("Paste the text first.")
            secret = txt.reveal(text, password)
        else:
            data = supplied if supplied is not None else (auto_row["stego_payload"] if auto_id else None)
            if data is None:
                return fail("Choose a picture first.")
            fmt = _image_format(data)
            if fmt is None:
                return fail("That file is not an image we can read.")
            # Every picture is read; which is a half or which piece comes first is worked out
            # from what is inside them, so the pictures can be given in any order.
            if any(_image_format(o) is None for o in others):
                return fail("One of the added files is not an image we can read.")
            raws = []
            for n, picture in enumerate([data] + others, 1):
                try:
                    raws.append(img.extract(picture, password=password))
                except img.PasswordError:
                    raise
                except img.NoPayloadError:
                    if not others:
                        return fail(_no_message_help(picture), "no_message")
                    return fail(f"Picture {n} has no hidden message from this site.", "need_part")
                except img.StegoError:
                    if not others:
                        raise
                    return fail(f"Picture {n} has no hidden message from this site.", "need_part")
            try:
                raw = extras.combine(raws)
            except extras.ShareMismatch as exc:
                return fail(str(exc), "need_part")
            secret = raw.decode("utf-8", errors="replace")
    except (img.PasswordError, txt.TextPasswordError):
        if password is not None:   # only a wrong guess counts, not a missing password
            attempts.fail(*keys)
        raise
    attempts.clear(mine)
    secret = extras.strip_legacy_expiry(secret)   # pictures made before self-destruct was removed still read cleanly
    out = dict(ok=True, message=secret)
    if auto_row:
        out["automatic"] = True
        if auto_id:
            out["auto_message_id"] = auto_id
    if fmt:
        out["format"] = fmt
    response = jsonify(out)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.post("/api/qr")
@login_required
def qr_code():
    """A QR code (PNG data URI) of a stego text, for scanning on a phone."""
    text = (request.get_json(silent=True) or {}).get("text", "")
    if not text:
        return fail("Nothing to put in the QR code.")
    try:
        return jsonify(ok=True, png=extras.qr_png_data_uri(text))
    except extras.QrTooLong as exc:
        return fail(str(exc))


if __name__ == "__main__":
    app.run(debug=False, port=int(os.environ.get("PORT", 5000)))
