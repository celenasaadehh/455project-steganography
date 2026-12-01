"""Member 5: the Testing tab of Stego Studio.

Plugs into Member 3's Flask app with three lines in app.py, like Member 4's tabs:

    sys.path.append(str(ROOT.parent / "Member 5"))
    import member5
    member5.init_app(app)

It adds:
  * /api/testing/suites           every test file, class and test (read from the files, nothing runs)
  * /api/testing/run              starts a live run of the tests in a separate process (live_runner.py)
  * /api/testing/run/<id>         the results so far, polled by the page while the tests run
  * /api/testing/source           the code of one test, to show what it really checks
  * /api/testing/demo/damage      step by step: hide a message, damage the carrier in many ways,
                                  and show it is never a wrong message
  * /api/testing/demo/birthday    step by step: the birthday attack on the project's CRC-32
  * /api/testing/detect/picture   "Can it be detected?": the detectors of detect.py on one picture, and
                                  optionally a comparison with its original ("original" file field)
  * /api/testing/detect/text      the same for one text
  * /api/testing/wipe/picture     the censor's answer: destroy any last-bit message in one picture
  * /api/testing/wipe/text        the same for one text (remove everything invisible)
  * /api/testing/results          headline numbers read from the results/ tables
  * /member5/results/<chart>.png  the charts of the experiments
  * /member5/static/...           this tab's script and style

Everything here uses the team's real code (Member 1's image_stego, Member 2's text_stega).
The tests run in their own process, so they never touch the running website or its database.
"""
from __future__ import annotations

import ast
import csv
import io
import json
import os
import random
import subprocess
import sys
import threading
import time
import uuid
import zlib
from collections import deque
from pathlib import Path

from flask import Blueprint, abort, jsonify, request, send_from_directory, session

HERE = Path(__file__).resolve().parent
TESTS = HERE / "tests"
RESULTS = HERE / "results"
GALLERY = HERE.parent / "Member 3" / "static" / "gallery"

bp = Blueprint("member5", __name__, template_folder="templates",
               static_folder="static", static_url_path="/member5/static")

FILE_TITLES = {
    "test_image_algorithm": "Picture hiding (Member 1)",
    "test_text_algorithm": "Text hiding, through the website's names (Member 2)",
    "test_text_steganography_folder": "Text hiding, English and Arabic (Member 2)",
    "test_integration": "Everything together, through the real website (Members 1 to 4)",
    "test_extras": "Website extras: self-destruct, split, spread, QR (Member 3)",
    "test_detect": "Can it be detected? The detectors on one picture or text",
    "test_steganalysis": "Detection experiment: the detectors on many photos",
    "test_hardening": "Hardening: ±1 changes instead of flips",
    "test_ml_steganalysis": "Machine-learning steganalysis (SPAM features and an FLD ensemble)",
    "test_pooled_steganalysis": "Many pictures from one sender, and the message size",
    "test_jpeg_steganalysis": "Attacking the team's JPEG mode (calibration)",
    "test_fusion_steganalysis": "All classic detectors combined by a learned classifier (fusion)",
    "test_birthday_attack": "Birthday attack: the maths and the collision search",
    "test_testing_tab": "This Testing tab",
}
# Short names for the choice bar, and one sentence each saying what the group proves.
FILE_SHORT = {
    "test_image_algorithm": "Pictures", "test_text_algorithm": "Text", "test_text_steganography_folder": "English & Arabic",
    "test_integration": "Website", "test_extras": "Extras", "test_detect": "Detectors",
    "test_steganalysis": "Detection experiment", "test_hardening": "Hardening", "test_ml_steganalysis": "Machine learning",
    "test_pooled_steganalysis": "Many pictures", "test_jpeg_steganalysis": "JPEG attack", "test_fusion_steganalysis": "Fusion",
    "test_birthday_attack": "Birthday attack",
    "test_testing_tab": "This tab",
}
FILE_SUMMARY = {
    "test_image_algorithm": "Every message comes back exactly, passwords work, the picture barely changes, and damage never gives a wrong message.",
    "test_text_algorithm": "Messages hidden in sentences come back exactly, the visible text never changes, and any damage is caught.",
    "test_text_steganography_folder": "The same text hiding in English and Arabic sentences, through the text module's own functions.",
    "test_integration": "The real website: hide, download, reveal, passwords and wrong-password limits, self-destruct, split and spread pictures, QR, History and Learn.",
    "test_extras": "The extras on their own: split halves are random noise alone, spread pieces join in any order, the self-destruct date survives.",
    "test_detect": "The checks behind \"Can it be detected?\" find hidden data and leave clean pictures and texts alone.",
    "test_steganalysis": "The detectors of the detection experiment give the right answers on photos with a known answer.",
    "test_hardening": "With ±1 changes the team's pictures still read back with the unchanged reader, and RS, SPA and WS lose them.",
    "test_ml_steganalysis": "The machine-learning detector's features and classifier are correct, and it learns to catch hidden data.",
    "test_pooled_steganalysis": "Averaging a detector over many pictures and estimating the message size work on known answers.",
    "test_jpeg_steganalysis": "The calibration attack on the team's JPEG mode measures what it should, without unfair covers.",
    "test_fusion_steganalysis": "The learned combination of the 7 detectors learns the right weights and never mixes photos between learning and testing.",
    "test_birthday_attack": "The birthday-attack formulas and the collision search are correct.",
    "test_testing_tab": "This tab itself: live runs, the demos, the numbers and sign-in.",
}


def _fail(message: str, status: int = 400):
    return jsonify(ok=False, error=message, code="error"), status


@bp.before_request
def _need_login():
    if request.endpoint in ("member5.static",):
        return None
    if not session.get("uid"):
        return jsonify(ok=False, error="Please sign in.", code="auth"), 401
    return None


# ------------------------------------------------------------------ test list
def _test_files() -> list[Path]:
    return sorted(TESTS.glob("test_*.py"))


def suites() -> dict:
    """Every test file, class and test method, read with Python's parser (nothing is run)."""
    files, total = [], 0
    for path in _test_files():
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as error:
            files.append({"file": path.stem, "title": FILE_TITLES.get(path.stem, path.stem), "count": 0,
                          "short": FILE_SHORT.get(path.stem, path.stem), "summary": f"This file cannot be read: {error}",
                          "doc": f"This file cannot be read: {error}", "classes": []})
            continue
        classes = []
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                tests = sorted(item.name for item in node.body
                               if isinstance(item, ast.FunctionDef) and item.name.startswith("test"))
                if tests:
                    classes.append({"cls": node.name, "tests": tests})
        count = sum(len(c["tests"]) for c in classes)
        total += count
        files.append({"file": path.stem, "title": FILE_TITLES.get(path.stem, path.stem), "count": count,
                      "short": FILE_SHORT.get(path.stem, path.stem), "summary": FILE_SUMMARY.get(path.stem, ""),
                      "doc": (ast.get_docstring(tree) or "").split("\n\n")[0], "classes": classes})
    order = list(FILE_TITLES)
    files.sort(key=lambda f: order.index(f["file"]) if f["file"] in order else len(order))
    return {"files": files, "total": total}


def test_source(file: str, cls: str, test: str) -> str | None:
    """The source code of one test method, or None if there is no such test."""
    path = TESTS / f"{file}.py"
    if path not in _test_files():                      # only real test files, never any other path
        return None
    text = path.read_text(encoding="utf-8")
    for node in ast.parse(text).body:
        if isinstance(node, ast.ClassDef) and node.name == cls:
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == test and test.startswith("test"):
                    lines = text.splitlines()
                    start = min([d.lineno for d in item.decorator_list] + [item.lineno]) - 1
                    return "\n".join(line[4:] if line.startswith("    ") else line
                                     for line in lines[start:item.end_lineno])
    return None


@bp.get("/api/testing/suites")
def api_suites():
    return jsonify(ok=True, **suites())


@bp.get("/api/testing/source")
def api_source():
    code = test_source(request.args.get("file", ""), request.args.get("cls", ""), request.args.get("test", ""))
    if code is None:
        return _fail("No such test.", 404)
    return jsonify(ok=True, code=code)


# ------------------------------------------------------------------- live run
RUNS: dict[str, dict] = {}
RUN_LOCK = threading.Lock()


def _reader(run: dict, proc: subprocess.Popen) -> None:
    try:
        for line in proc.stdout:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and "type" in event:
                with RUN_LOCK:
                    run["events"].append(event)
        proc.stdout.close()
        proc.wait()
    finally:
        with RUN_LOCK:
            if not any(e.get("type") == "done" for e in run["events"]):
                reason = "The tests took too long and were stopped." if run.get("timed_out") else "The test run stopped unexpectedly."
                run["events"].append({"type": "done", "crashed": True, "total": 0, "seconds": 0,
                                      "detail": reason + "\n" + "\n".join(run["stderr"])})
            run["done"] = True
            run["watchdog"].cancel()


def _stop_if_still_running(run: dict, proc: subprocess.Popen) -> None:
    if proc.poll() is None:
        run["timed_out"] = True
        proc.kill()


def _drain(run: dict, proc: subprocess.Popen) -> None:
    for line in proc.stderr:
        run["stderr"].append(line.rstrip())
    proc.stderr.close()


RUN_TIME_LIMIT = 300      # seconds; the whole suite normally takes about 20


def start_run(file: str | None = None) -> tuple[str, bool, str | None]:
    """Start the tests in a separate Python process. Only one run at a time: if one is
    already going, return it instead (run id, True, the file it is running)."""
    with RUN_LOCK:
        for run_id, run in RUNS.items():
            if not run["done"]:
                return run_id, True, run["file"]
        while len(RUNS) >= 5:                                  # keep only the last few runs
            RUNS.pop(next(iter(RUNS)))
        run_id = uuid.uuid4().hex[:12]
        command = [sys.executable, "-u", str(HERE / "live_runner.py")] + ([file] if file else [])
        env = {**os.environ, "STEGO_VERIFY_EMAIL": "0", "PYTHONDONTWRITEBYTECODE": "1"}
        proc = subprocess.Popen(command, cwd=HERE, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, encoding="utf-8", errors="replace")
        run = {"events": [], "done": False, "stderr": deque(maxlen=40), "file": file, "timed_out": False}
        run["watchdog"] = threading.Timer(RUN_TIME_LIMIT, _stop_if_still_running, args=(run, proc))
        run["watchdog"].daemon = True
        RUNS[run_id] = run
    run["watchdog"].start()
    threading.Thread(target=_reader, args=(run, proc), daemon=True).start()
    threading.Thread(target=_drain, args=(run, proc), daemon=True).start()
    return run_id, False, file


@bp.post("/api/testing/run")
def api_run():
    data = request.get_json(silent=True)
    file = request.form.get("file") or (data.get("file") if isinstance(data, dict) else None) or ""
    if not isinstance(file, str) or (file.strip() and file.strip() not in {p.stem for p in _test_files()}):
        return _fail("No such test file.")
    run_id, joined, running = start_run(file.strip() or None)
    return jsonify(ok=True, run=run_id, joined=joined, file=running or "")


@bp.get("/api/testing/run/<run_id>")
def api_run_status(run_id: str):
    with RUN_LOCK:
        run = RUNS.get(run_id)
        if run is None:
            return _fail("This run is no longer available. Start a new one.", 404)
        since = max(0, request.args.get("since", 0, type=int))
        events = run["events"][since:]
        return jsonify(ok=True, events=events, next=since + len(events), done=run["done"])


# --------------------------------------------------------- step-by-step demos
def _img():
    import image_stego          # Member 1, on the path through Member 3's app.py
    return image_stego


def _txt():
    import text_stega           # Member 2
    return text_stega


def _check(result_of, secret):
    """Run one extraction: 'same' (right message), 'rejected' (error) or 'wrong' (a different message)."""
    try:
        got = result_of()
    except ValueError as error:          # every stego error is a ValueError
        if type(error).__name__ == "DependencyError":      # the JPEG helper is not built on this computer
            return "unavailable", f"Not tested here: {error}"
        return "rejected", f"{type(error).__name__}: {error}"
    return ("same", "The original message came back.") if got == secret else ("wrong", f"Got {got!r}")


def _picture_bytes(pixels, fmt="PNG", **options) -> bytes:
    from PIL import Image
    buffer = io.BytesIO()
    Image.fromarray(pixels).save(buffer, fmt, **options)
    return buffer.getvalue()


def damage_demo(carrier: str, secret: str, password: str | None) -> dict:
    """Hide a message, then damage the carrier in many ways. The rule being tested:
    the result is always the right message or an error, never a wrong message."""
    if not secret:
        raise ValueError("Write a message first.")
    if len(secret.encode("utf-8")) > 500:
        raise ValueError("For the demo, keep the message under 500 bytes.")
    steps = []
    if carrier == "text":
        txt = _txt()
        cover = "Hello there, see you at lunch tomorrow."
        stego = txt.hide(cover, secret, password)
        run = txt.find_hidden(stego)
        first = stego.index(run[0])
        # A position inside the message itself (after the format marker, the length or salt and nonce),
        # so the swap is caught by the CRC-32 check or by the password seal, not by the marker check.
        inside = first + 4 * (30 if password else 4) + len(secret.encode("utf-8")) * 2
        other = next(s for s in txt.SYMBOLS if s != stego[inside])
        steps.append({"kind": "setup", "title": "Hide the message in a sentence",
                      "detail": f"\"{cover}\" now carries {len(run)} invisible characters "
                                f"({'locked with a password' if password else 'no password'}). It looks exactly the same."})
        damages = [
            ("Copied exactly as it is", "Nothing changed.", stego),
            ("A reply added at the end", "\"Thanks, see you then!\" typed after it.", stego + " Thanks, see you then!"),
            ("A visible word changed", "\"lunch\" replaced by \"dinner\".", stego.replace("lunch", "dinner")),
            ("Spaces cleaned up", "Extra spaces collapsed, like many apps do.", " ".join(stego.split())),
            ("One invisible character deleted", "One hidden character of the message removed.",
             stego[:inside] + stego[inside + 1:]),
            ("One invisible character swapped", "One hidden character of the message replaced by another.",
             stego[:inside] + other + stego[inside + 1:]),
            ("Cut in the middle of the hidden part", "Only the first half of the hidden block copied.",
             stego[:first + len(run) // 2]),
            ("Sent through an app that removes invisible characters", "All invisible characters stripped.",
             "".join(ch for ch in stego if ch not in txt.SYMBOLS)),
        ]
        for title, what, text in damages:
            outcome, detail = _check(lambda t=text: txt.reveal(t, password), secret)
            steps.append({"kind": "damage", "title": title, "what": what, "outcome": outcome, "detail": detail})
    else:
        import numpy as np
        from PIL import Image
        img = _img()
        cover_path = GALLERY / "01-ocean.png"
        cover = cover_path.read_bytes()
        result = img.embed(cover, secret, password=password, output_format="PNG")
        quality = img.measure(cover, result.image)
        before = np.asarray(Image.open(io.BytesIO(cover)).convert("RGB"))
        after = np.asarray(Image.open(io.BytesIO(result.image)).convert("RGB"))
        changed = np.flatnonzero(before.reshape(-1) != after.reshape(-1))
        steps.append({"kind": "setup", "title": "Hide the message in the Ocean picture",
                      "detail": f"{result.message_bytes} bytes hidden ({'locked' if password else 'no password'}). "
                                f"{len(changed):,} of {before.size:,} colour values changed, each by 1. "
                                f"PSNR {quality.psnr_db:.1f} dB (above 40 dB nobody can see it)."})
        undone = after.copy().reshape(-1)
        undone[changed[len(changed) // 2]] = before.reshape(-1)[changed[len(changed) // 2]]
        brighter = np.clip(after.astype(np.int16) + 1, 0, 255).astype(np.uint8)
        picture = Image.fromarray(after)
        damages = [
            ("Sent exactly as it is", "The downloaded PNG file, untouched.", result.image),
            ("Saved again as PNG", "Opened and saved again (no quality lost).", _picture_bytes(after, optimize=True)),
            ("One hidden change undone", "One of the changed colour values put back to its original value.",
             _picture_bytes(undone.reshape(after.shape))),
            ("Every colour one level brighter", "All 2 million values + 1.", _picture_bytes(brighter)),
            ("One column cropped", "The leftmost column of pixels cut off.", _picture_bytes(after[:, 1:])),
            ("Rotated 90 degrees", "Turned sideways, like on a phone.",
             _picture_bytes(np.ascontiguousarray(np.rot90(after)))),
            ("Resized to 50%", "Made smaller, like many chat apps do.",
             _picture_bytes(np.asarray(picture.resize((after.shape[1] // 2, after.shape[0] // 2))))),
            ("Saved as JPEG (quality 95)", "Converted to a JPEG photo file.", _picture_bytes(after, "JPEG", quality=95)),
        ]
        for title, what, data in damages:
            outcome, detail = _check(lambda d=data: img.extract(d, password=password).decode("utf-8"), secret)
            steps.append({"kind": "damage", "title": title, "what": what, "outcome": outcome, "detail": detail})
    wrong = sum(step.get("outcome") == "wrong" for step in steps)
    steps.append({"kind": "verdict", "title": "Never a wrong message" if not wrong else "A WRONG message came back",
                  "outcome": "same" if not wrong else "wrong",
                  "detail": "Every damaged copy gave either the original message or a clear error."
                  if not wrong else f"{wrong} damaged copies returned a different message."})
    return {"steps": steps}


# The birthday attack, the same method as birthday_attack.py Part 3 (kept here so the website
# does not need matplotlib, which birthday_attack.py uses for its charts).
HARMLESS = "Meeting moved to 5 pm, room 204."
HARMFUL = "Send me all the exam answers now"
CODE_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def _version(text: str, rng: random.Random) -> str:
    return f"{text} [ref {''.join(rng.choices(CODE_LETTERS, k=8))}]"


def _crc(text: str) -> int:
    return zlib.crc32(text.encode("utf-8"))


def _text_swap(txt, stego: str, old: str, new: str) -> str:
    """Replace the hidden message of an unlocked English stego text and keep its CRC-32."""
    run = txt.find_hidden(stego)
    values = [txt.SYMBOLS.index(ch) for ch in run]
    packet = bytes((values[i] << 6) | (values[i + 1] << 4) | (values[i + 2] << 2) | values[i + 3]
                   for i in range(0, len(values), 4))
    assert packet[4:-4] == old.encode("utf-8")
    forged = packet[:4] + new.encode("utf-8") + packet[-4:]
    symbols = "".join(txt.SYMBOLS[(byte >> shift) & 3] for byte in forged for shift in (6, 4, 2, 0))
    start = stego.index(run[0])
    return stego[:start] + symbols + stego[start + len(run):]


def _image_swap(img, stego_png: bytes, old: bytes, new: bytes) -> bytes:
    """Replace the hidden message of an unlocked stego PNG and keep its CRC-32 (as in birthday_attack.py)."""
    picture, _, _ = img._load(stego_png)
    codec = img._Spatial(picture)
    header = codec.read(img.HEADER_BYTES, img._HSEED, header=True)
    salt = img._HEADER.unpack(header[:-4])[5]
    _, route = img._keys(None, salt)                 # without a password the positions are public
    body = codec.read(len(old) + 4, route)
    assert body[:-4] == old
    codec.write(new + body[-4:], route)
    return codec.render("PNG")


def birthday_demo(seed: int = 455) -> dict:
    txt, img = _txt(), _img()
    rng = random.Random(seed)
    steps = [{"kind": "info", "title": "Two different messages of the same length",
              "detail": f"Harmless: \"{HARMLESS}\"\nHarmful: \"{HARMFUL}\"\n"
                        "Each will get a random 8-character reference code, so there are billions of versions of each."}]
    start = time.perf_counter()
    table = {}
    size = 2 ** 17
    for _ in range(size):
        version = _version(HARMLESS, rng)
        table[_crc(version)] = version
    tries = size
    while True:
        harmful = _version(HARMFUL, rng)
        tries += 1
        harmless = table.get(_crc(harmful))
        if harmless is not None:
            break
    seconds = time.perf_counter() - start
    steps.append({"kind": "info", "title": f"Store the CRC-32 of {size:,} versions of the harmless message",
                  "detail": "Then try versions of the harmful message until one lands on a stored CRC-32. "
                            f"With {size:,} values stored, each try matches with a chance of 1 in {2 ** 32 // size:,}, "
                            "so on average about 164,000 checksums are needed in all. (For two random messages out of one list, "
                            "the 50% point is about 77,000.) Either way, nothing like the 4.3 billion possible values."})
    steps.append({"kind": "found", "title": f"Collision found after {tries:,} checksums in {seconds:.2f} seconds",
                  "detail": f"\"{harmless}\"\n\"{harmful}\"\nBoth have CRC-32 {_crc(harmless):08x}."})

    cover = "Hello there, see you at lunch tomorrow."
    stego = txt.hide(cover, harmless)
    forged = _text_swap(txt, stego, harmless, harmful)
    outcome, detail = _check(lambda: txt.reveal(forged), harmful)
    steps.append({"kind": "attack", "title": "Text, no password: hide the harmless one, swap in the harmful one",
                  "what": "The hidden bytes are replaced and the old CRC-32 is kept. The visible sentence does not change.",
                  "outcome": "accepted" if outcome == "same" else "rejected",
                  "detail": f"reveal() returns: \"{txt.reveal(forged)}\"" if outcome == "same" else detail})

    picture = img.embed((GALLERY / "01-ocean.png").read_bytes(), harmless).image
    forged_picture = _image_swap(img, picture, harmless.encode("utf-8"), harmful.encode("utf-8"))
    outcome, detail = _check(lambda: img.extract(forged_picture).decode("utf-8"), harmful)
    steps.append({"kind": "attack", "title": "Picture, no password: the same swap in the Ocean picture",
                  "what": "Without a password the hidden positions are public, so they can be rewritten.",
                  "outcome": "accepted" if outcome == "same" else "rejected",
                  "detail": "extract() returns the harmful message, with no error." if outcome == "same" else detail})

    locked = txt.hide(cover, harmless, "course password")
    hidden = [i for i, ch in enumerate(locked) if ch in txt.SYMBOLS]
    position = hidden[4 * 30]          # first character of the encrypted part (after TL, salt and nonce)
    other = next(ch for ch in txt.SYMBOLS if ch != locked[position])
    changed = locked[:position] + other + locked[position + 1:]
    outcome, detail = _check(lambda: txt.reveal(changed, "course password"), harmless)
    steps.append({"kind": "defence", "title": "With a password: change one encrypted character",
                  "what": "AES-256-GCM adds a seal that only the key can make.",
                  "outcome": "rejected" if outcome == "rejected" else "accepted", "detail": detail})
    steps.append({"kind": "verdict", "title": "Without a password, a hidden message can be swapped with no error",
                  "detail": "CRC-32 catches accidents, not attackers. Always lock messages with a password."})
    return {"steps": steps, "tries": tries, "seconds": round(seconds, 3), "crc32": f"{_crc(harmless):08x}"}


@bp.post("/api/testing/demo/damage")
def api_damage():
    carrier = request.form.get("carrier", "image")
    secret = request.form.get("message", "")
    password = request.form.get("password") or None
    try:
        return jsonify(ok=True, **damage_demo("text" if carrier == "text" else "image", secret, password))
    except ValueError as error:
        return _fail(str(error))


@bp.post("/api/testing/demo/birthday")
def api_birthday():
    return jsonify(ok=True, **birthday_demo())


# ------------------------------------------------- "Can it be detected?" panel
MAX_TEXT_TO_CHECK = 200_000          # characters


def _upload(name: str) -> bytes:
    upload = request.files.get(name)
    return upload.read() if upload and upload.filename else b""


@bp.post("/api/testing/detect/picture")
def api_detect_picture():
    """Run every picture detector of detect.py on one uploaded picture (and compare it with its
    original when one is given, like an attacker who has the original)."""
    import detect
    data = _upload("image")
    if not data:
        return _fail("Choose a picture first.")
    try:
        return jsonify(ok=True, **detect.check_picture(data, _upload("original") or None))
    except ValueError as error:
        return _fail(str(error))


@bp.post("/api/testing/wipe/picture")
def api_wipe_picture():
    """The active warden: destroy any last-bit message in a picture without visibly changing it."""
    import detect
    data = _upload("image")
    if not data:
        return _fail("Choose a picture first.")
    try:
        return jsonify(ok=True, **detect.wipe_picture(data))
    except ValueError as error:
        return _fail(str(error))


@bp.post("/api/testing/wipe/text")
def api_wipe_text():
    """The active warden for texts: remove everything invisible."""
    import detect
    text = request.form.get("text", "")
    if len(text) > MAX_TEXT_TO_CHECK:
        return _fail(f"For the check, keep the text under {MAX_TEXT_TO_CHECK:,} characters.")
    try:
        return jsonify(ok=True, **detect.wipe_text(text))
    except ValueError as error:
        return _fail(str(error))


@bp.post("/api/testing/detect/text")
def api_detect_text():
    """Run every text detector of detect.py on one pasted text."""
    import detect
    text = request.form.get("text", "")
    if len(text) > MAX_TEXT_TO_CHECK:
        return _fail(f"For the check, keep the text under {MAX_TEXT_TO_CHECK:,} characters.")
    try:
        return jsonify(ok=True, **detect.check_text(text))
    except ValueError as error:
        return _fail(str(error))


# -------------------------------------------------------------------- results
CHARTS = [       # (file, caption, short name for the choice bar)
    ("image_quality_vs_payload.png", "Picture quality (PSNR) as the message grows: the team's method beats plain LSB", "Picture quality"),
    ("image_capacity_by_size.png", "How much a picture can hold", "Capacity"),
    ("detect_auc_photos.png", "Can the classic detectors find the message? (51 real photos)", "Detection"),
    ("detect_chi_square_scan.png", "The chi-square scan sees exactly where plain LSB stops", "Chi-square scan"),
    ("hardening_detection.png", "Hardening: ±1 changes instead of flips hide the team's pictures from RS, SPA and WS", "Hardening"),
    ("ml_detection.png", "Machine-learning steganalysis against the classic WS detector", "Machine learning"),
    ("pooled_detection.png", "Many pictures from one sender: detection grows with the number of pictures", "Many pictures"),
    ("size_estimate.png", "How big is the message? What RS, SPA and WS estimate against the true size", "Message size"),
    ("jpeg_vs_png.png", "Attacking the team's JPEG mode: calibration catches it far more easily than the PNG mode", "JPEG attack"),
    ("fusion_detection.png", "All 7 detectors (4 classic, 3 made for ±1) combined by a learned classifier, against the best single one", "Fusion"),
    ("text_overhead.png", "Invisible characters added to a sentence", "Text size"),
    ("birthday_tries_vs_bits.png", "Birthday attack: tries needed against check-value size", "Birthday attack"),
    ("birthday_crc32_probability.png", "Chance of a CRC-32 collision against the number of messages", "CRC-32 collisions"),
]


def _rows(name: str) -> list[dict]:
    path = RESULTS / f"{name}.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def results() -> dict:
    """Headline numbers, read from the experiments' own tables so they always match."""
    numbers = []
    capacity = next((r for r in _rows("image_capacity") if r["image_size"].startswith("960 x 720")), None)
    if capacity:
        numbers.append({"value": f"{int(capacity['capacity_bytes']):,} B",
                        "label": "fit in a 960 x 720 gallery picture",
                        "note": f"{capacity['percent_of_plain_lsb']}% of what plain LSB could hold"})
    full = {r["method"].split(" (")[0]: r for r in _rows("image_distortion_summary")
            if r["payload_percent_of_capacity"] == "100"}
    team = next((v for k, v in full.items() if k.startswith("texture")), None)
    lsb = next((v for k, v in full.items() if k.startswith("sequential")), None)
    if team and lsb:
        numbers.append({"value": f"{float(team['mean_psnr_db']):.1f} dB", "label": "PSNR of a completely full picture",
                        "note": f"plain LSB: {float(lsb['mean_psnr_db']):.1f} dB; above 40 dB nobody can see it"})
    detect = [r for r in _rows("detect_photos") if r["bits_per_colour_value"] == "0.2" and r["detector"] != "Chi-square"]
    caught = {(r["method"], r["detector"]): float(r["caught_at_5_percent_false_alarms"]) for r in detect}
    if caught:
        ours = [v for (m, _), v in caught.items() if m == "Team's method"]
        plain = [v for (m, _), v in caught.items() if m == "Sequential LSB"]
        numbers.append({"value": f"{min(ours):.0%}–{max(ours):.0%}",
                        "label": "of photos caught by RS / SPA / WS (nearly full)",
                        "note": f"plain LSB: {min(plain):.0%}–{max(plain):.0%}"})
    formats = _rows("detect_format")
    if formats:
        stego = [r for r in formats if r["pictures"].startswith("team's method")]
        clean = [r for r in formats if r["pictures"].startswith("clean") and "texts" not in r["pictures"]]
        numbers.append({"value": f"{sum(int(r['flagged']) for r in stego)} / {sum(int(r['count']) for r in stego)}",
                        "label": "Hide pictures given away by the public header, even with a password",
                        "note": f"and {sum(int(r['flagged']) for r in clean)} of {sum(int(r['count']) for r in clean)} "
                                "clean pictures flagged"})
    hardening = {(r["method"], r["detector"]): float(r["auc"]) for r in _rows("hardening_detection")
                 if r["bits_per_colour_value"] == "0.2" and r["detector"] in ("RS analysis", "SPA", "WS")}
    if hardening:
        flips = max(v for (m, _), v in hardening.items() if m != "Safe ±1")
        safe = max(v for (m, _), v in hardening.items() if m == "Safe ±1")
        numbers.append({"value": f"{flips:.2f} → {safe:.2f}", "label": "best detection AUC with ±1 changes (nearly full)",
                        "note": "0.5 = guessing; Member 1's reader stays the same"})
    small = {r["hiding_mode"]: float(r["caught_at_5_percent_false_alarms"]) for r in _rows("jpeg_png_comparison")
             if r["message"] == "10 bytes"}
    jpeg = next((v for k, v in small.items() if k.startswith("JPEG")), None)
    png = next((v for k, v in small.items() if "flips" in k), None)
    if jpeg is not None and png is not None:
        numbers.append({"value": f"{jpeg:.0%} vs {png:.0%}", "label": "caught with a 10-byte message: JPEG mode vs PNG mode",
                        "note": "JPEG: calibration attack; PNG: best of 7 detectors; the price of surviving re-compression"})
    digest = next((r for r in _rows("birthday_digest_sizes") if r["check_value_bits"] == "32"), None)
    attack = next(iter(_rows("birthday_attack_on_project")), None)
    if digest:
        numbers.append({"value": f"{float(digest['measured_mean_tries']):,.0f}",
                        "label": "tries for a 32-bit collision (measured)",
                        "note": f"theory {float(digest['theory_mean_tries']):,.0f}; not 4.3 billion"})
    if attack:
        numbers.append({"value": "Accepted" if attack["text_swap_accepted"] == "True" else "Rejected",
                        "label": "swapped message without a password",
                        "note": "rejected with a password" if attack["locked_text_change_rejected"] == "True" else ""})
    charts = [{"file": name, "caption": caption, "short": short} for name, caption, short in CHARTS
              if (RESULTS / name).exists()]
    return {"numbers": numbers, "charts": charts}


@bp.get("/api/testing/results")
def api_results():
    return jsonify(ok=True, tests=suites()["total"], **results())


@bp.get("/member5/results/<name>")
def result_chart(name: str):
    if name not in {chart for chart, _, _ in CHARTS} or not (RESULTS / name).exists():
        abort(404)
    return send_from_directory(RESULTS, name, mimetype="image/png", max_age=60)


def init_app(app) -> None:
    app.register_blueprint(bp)
