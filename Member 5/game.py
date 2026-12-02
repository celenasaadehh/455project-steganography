"""The Testing tab's game: Alice, Bob and Wendy (the prisoners' problem, Simmons 1983).

Alice and Bob are in prison and may write to each other, but Wendy the warden reads every letter.
Alice hides a secret in a photo; if Wendy suspects a hidden message, the letter is held and Wendy
wins the round; if not, Bob opens it and reads the secret. Everything here uses the team's real
code: Member 1's image_stego hides and reads, detect.py is Wendy's set of detectors, and
hardening.py switches the hiding between last-bit flips and safe ±1.

One round (send_letter) returns every step, so the page can show them one after another.
"""
from __future__ import annotations

import base64
import io
import threading
from functools import lru_cache

import numpy as np
from PIL import Image

import common
import detect
import hardening

image_stego = common.image_stego

# Real photos from scikit-image (the same ones as the detection experiments). The website's gallery
# pictures are not used: they are public, so Wendy would simply compare with the original.
PHOTOS = {"coffee": "Coffee", "chelsea": "Cat", "astronaut": "Astronaut", "rocket": "Rocket"}
MODES = {
    "flips": "PNG, last-bit flips (the team's method before the fix)",
    "safe": "PNG, safe ±1 (the fix, now in Member 1's code)",
    "jpeg": "JPEG, WhatsApp-safe",
}
FILLS = {"small": 0.0, "half": 0.5, "full": 1.0}      # small: only the letter the player wrote
MAX_SECRET = 200
# Calibrated blockiness (jpeg_steganalysis.py): clean JPEG versions of the four photos score between about
# -0.2 and 0.3, and the team's JPEG letters between about 1.0 (a one-letter note in the Coffee photo) and 4.7
# (a full letter); on the 256 x 256 test tiles of results/jpeg_detection.csv, 0.01 and 3 to 4. So Wendy is
# suspicious above 0.6 (twice the highest clean photo) and holds a JPEG letter above 1.
JPEG_SUSPECT = 0.6
JPEG_THRESHOLD = 1.0
JPEG_MAP_LEVELS = 8                 # the change map of a JPEG letter marks pixels that moved by more than this
# Only one hiding at a time: flips() and plus_minus_one() swap Member 1's write step while they run.
_LOCK = threading.Lock()
FILLER = ("The food here is the same every day and the yard is cold in the morning. I read the books you "
          "sent, twice. Tell mother I am well and that I think of the garden. ")


@lru_cache(maxsize=None)
def cover(name: str) -> bytes:
    """The photo as PNG bytes."""
    if name not in PHOTOS:
        raise ValueError("Pick one of the photos.")
    try:
        import skimage.data
    except ImportError:
        raise ValueError("The game's photos come with scikit-image: start the website with Member 5's Python "
                         "(see Member 5/README.md).") from None
    pixels = np.asarray(getattr(skimage.data, name)())
    if pixels.ndim == 3 and pixels.shape[2] == 4:
        pixels = pixels[:, :, :3]
    buffer = io.BytesIO()
    Image.fromarray(pixels).save(buffer, "PNG")
    return buffer.getvalue()


def thumbnail(data: bytes, max_side: int = 360) -> str:
    """A small PNG of a picture, as a data URL for the page."""
    with Image.open(io.BytesIO(data)) as picture:
        picture = picture.convert("RGB")
        picture.thumbnail((max_side, max_side))
        buffer = io.BytesIO()
        picture.save(buffer, "PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


@lru_cache(maxsize=None)
def photos() -> list[dict]:
    return [{"id": name, "name": label, "image": thumbnail(cover(name), 160)} for name, label in PHOTOS.items()]


def _pixels(data: bytes, size: tuple[int, int] | None = None) -> np.ndarray:
    with Image.open(io.BytesIO(data)) as picture:
        picture = picture.convert("RGB")
        if size and picture.size != size:
            picture = picture.resize(size, Image.LANCZOS)
        return np.asarray(picture).astype(np.int16)


def letter(secret: str, size: int) -> bytes:
    """Alice's letter: the secret, then ordinary prison news until it is `size` bytes long."""
    text = secret.encode()
    if len(text) >= size:
        return text
    news = (FILLER * (size // len(FILLER) + 1)).encode()[: size - len(text) - 1]
    return text + b"\n" + news


def _hide(cover_png: bytes, message: bytes, password: str | None, mode: str, seed: int):
    fmt = "JPEG" if mode == "jpeg" else "PNG"
    side = image_stego.MESSENGER_MAX_SIDE if mode == "jpeg" else None
    with _LOCK:
        if mode == "flips":
            with hardening.flips():
                return image_stego.embed(cover_png, message, password=password, output_format=fmt, max_side=side)
        if mode == "safe":
            with hardening.plus_minus_one(np.random.default_rng(seed)):
                return image_stego.embed(cover_png, message, password=password, output_format=fmt, max_side=side)
        return image_stego.embed(cover_png, message, password=password, output_format=fmt, max_side=side)


def _jpeg_scanner(stego: bytes) -> dict:
    import jpeg_steganalysis as js
    y, y_reference = js.luminance(stego), js.luminance(js.calibrate(stego))
    score = float(js.blockiness(y) - js.blockiness(y_reference))
    level = "strong" if score > JPEG_THRESHOLD else "weak" if score > JPEG_SUSPECT else "none"
    return {"kind": "detector", "title": "Calibrated blockiness (the JPEG attack)", "level": level, "value": round(score, 3),
            "detail": f"Wendy crops 4 pixels and re-saves the picture, which gives her an estimate of the clean photo, then "
                      f"compares the jumps at the 8 x 8 block edges. Score {score:.2f}. Clean JPEG versions of these photos "
                      f"score between about -0.2 and 0.3, and the team's JPEG letters between about 1.0 (a one-letter note) and "
                      f"4.7 (a full letter). Above {JPEG_SUSPECT:g} she is suspicious, above {JPEG_THRESHOLD:g} she holds the letter."}


def wendy(stego: bytes, mode: str, knows_code: bool) -> tuple[list[dict], dict]:
    """Wendy's checks on one letter, and her decision."""
    checks: list[dict] = []
    if mode == "jpeg":
        checks.append(_jpeg_scanner(stego))
        report = detect.check_picture(stego)
    else:
        report = detect.check_picture(stego)
        checks += [s for s in report["steps"] if s["kind"] == "visual"]
        checks += [s for s in report["steps"] if s["kind"] == "detector"]
    own = next((s for s in report["steps"] if s["title"].startswith("Our own format")), None)
    if knows_code and own:
        checks.append({**own, "title": "Wendy has the team's code: she reads the public header"})
    levels = [c.get("level") for c in checks if c["kind"] == "detector"]
    strong, weak = levels.count("strong"), levels.count("weak")
    found = any(c.get("outcome") == "found" for c in checks)
    # Clean photos and safe ±1 letters give at most one weak sign; three signs together make Wendy sure.
    if found or (mode == "jpeg" and strong) or strong >= 2 or strong + weak >= 3:
        decision = {"outcome": "held", "title": "Letter held",
                    "detail": "Wendy is sure there is a hidden message: the letter never reaches Bob."
                    if found or mode == "jpeg" else f"{strong + weak} of Wendy's detectors give a sign at once: she is sure."}
    elif mode == "jpeg" and weak:
        decision = {"outcome": "suspicious", "title": "Suspicious",
                    "detail": "The JPEG score is above every clean version of these photos, but not high enough for Wendy "
                              "to be sure. She lets the letter through, but in the prisoners' problem suspicion is "
                              "enough: she now watches Alice and Bob."}
    elif strong or weak >= 2:
        decision = {"outcome": "suspicious", "title": "Suspicious",
                    "detail": "Two detectors give a sign. Clean photos sometimes do too, so Wendy lets the letter through, "
                              "but in the prisoners' problem suspicion is enough: she now watches Alice and Bob."}
    elif weak:
        decision = {"outcome": "passed", "title": "Letter passed",
                    "detail": "Only one weak sign, of a kind some clean photos also give: nothing Wendy can act on."}
    else:
        decision = {"outcome": "passed", "title": "Letter passed",
                    "detail": "Nothing Wendy checked shows a hidden message."}
    return checks, decision


def send_letter(photo: str, mode: str, fill: str, secret: str, password: str | None = None,
                knows_code: bool = False, seed: int = 0) -> dict:
    """One round: Alice hides, Wendy inspects, Bob reads (if the letter passes)."""
    if mode not in MODES:
        raise ValueError("Pick how Alice hides the letter.")
    if fill not in FILLS:
        raise ValueError("Pick how long the letter is.")
    secret = (secret or "").strip()
    if not secret:
        raise ValueError("Write Alice's secret first.")
    if len(secret) > MAX_SECRET:
        raise ValueError(f"Keep the secret under {MAX_SECRET} characters.")
    password = password or None
    cover_png = cover(photo)
    fmt = "JPEG" if mode == "jpeg" else "PNG"
    side = image_stego.MESSENGER_MAX_SIDE if mode == "jpeg" else None
    room = image_stego.capacity(cover_png, fmt, encrypted=bool(password), max_side=side).max_message_bytes
    size = max(len(secret.encode()), int(room * FILLS[fill]))
    if len(secret.encode()) > room:
        raise ValueError(f"This photo holds only {room} bytes in this mode: write a shorter secret.")
    message = letter(secret, min(size, room))
    result = _hide(cover_png, message, password, mode, seed)
    stego = result.image

    after = _pixels(stego)          # the JPEG mode may shrink the photo first: compare at the stego picture's size
    before = _pixels(cover_png, (after.shape[1], after.shape[0]))
    diff = np.abs(after - before)
    mse = float((diff.astype(np.float64) ** 2).mean())
    psnr = None if mse == 0 else round(10 * np.log10(255 ** 2 / mse), 1)
    # Where the picture really changed, for the page to show (red marks on a dimmed copy). The JPEG mode
    # re-compresses everything, so there the map shows only the pixels that moved by more than 8 levels.
    moved = (diff > (JPEG_MAP_LEVELS if mode == "jpeg" else 0)).any(axis=2)
    marked = before.astype(np.uint8).copy()
    marked[moved] ^= 1                                    # any difference is enough for the map
    changes = detect.change_map_png(marked, before.astype(np.uint8), 360)
    share = float(moved.mean())
    shown = "under 1%" if 0 < share < 0.005 else f"{share:.0%}"
    note = (f"Red: the pixels that moved by more than {JPEG_MAP_LEVELS} levels ({shown} of the picture)."
            if mode == "jpeg" else f"Red: every pixel with a changed value ({shown} of the pixels, each value by 1).")
    alice = {"photo": PHOTOS[photo], "mode": MODES[mode], "mode_id": mode, "format": result.output_format,
             "changes": changes, "changes_note": note,
             "secret": secret, "letter_bytes": len(message), "capacity_bytes": result.capacity_bytes,
             "share": round(len(message) / result.capacity_bytes, 3), "locked": bool(password),
             "values": int(diff.size), "changed": int(np.count_nonzero(diff)), "largest_change": int(diff.max()),
             "psnr": psnr, "cover": thumbnail(cover_png), "stego": thumbnail(stego),
             "file": "data:" + result.media_type + ";base64," + base64.b64encode(stego).decode()}

    checks, decision = wendy(stego, mode, knows_code)
    if decision["outcome"] == "held":
        bob = {"outcome": "never", "detail": "The letter was held, so Bob never receives it."}
    else:
        try:
            read = image_stego.extract(stego, password=password)
            same = read == message
            bob = {"outcome": "read" if same else "wrong", "secret": read.decode(errors="replace").split("\n")[0],
                   "detail": "Bob reads exactly what Alice wrote." if same else "Bob read something else."}
        except image_stego.StegoError as error:
            bob = {"outcome": "error", "detail": str(error)}
    # The prisoners' problem: Alice and Bob win only if Bob reads the letter AND Wendy suspects nothing.
    winner = "alice" if decision["outcome"] == "passed" and bob["outcome"] == "read" else "wendy"
    # For the page's gauges: where a reading starts to count as a weak or a strong sign.
    scale = ({"weak": JPEG_SUSPECT, "strong": JPEG_THRESHOLD, "top": 5.0} if mode == "jpeg"
             else {"weak": 0.06, "strong": 0.15, "top": 0.3})
    return {"alice": alice, "wendy": {"checks": checks, "decision": decision, "knows_code": knows_code, "scale": scale},
            "bob": bob, "winner": winner}
