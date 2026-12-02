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
  * /api/testing/game/photos      the game (Alice, Bob and Wendy): the photos and choices
  * /api/testing/game/send        one round of the game: Alice hides, Wendy inspects, Bob reads (game.py)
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

# The test files are the levels of the "Run the tests" game, in this order, in three worlds that follow
# the work: does it work (the tester), can it be broken (the hacker), can it be fixed (the defender).
# The tests also run in this order (see start_run), so the levels light up one after another.
WORLDS = [
    {"id": "works", "title": "Does it work?", "role": "The tester",
     "summary": "Every feature of the team's code, through its own functions and through the real website."},
    {"id": "broken", "title": "Can it be broken?", "role": "The hacker",
     "summary": "The attacks from the research: a forged message, the classic and learned detectors, many pictures."},
    {"id": "fixed", "title": "Can it be fixed?", "role": "The defender",
     "summary": "The fix for what the attacks found, checked to keep every message readable."},
]
LEVELS = [
    {"file": "test_image_algorithm", "world": "works", "short": "Pictures", "title": "Picture hiding (Member 1)",
     "summary": "Every message comes back exactly, passwords work, the picture barely changes, and damage never gives a wrong message.",
     "bullets": ["Each colour value changes by at most 1 out of 255",
                 "Cropped, resized or damaged pictures give an error, never a wrong message",
                 "A wrong or missing password is refused"],
     "flow": ["Picture + secret", "Hide", "Damage it", "Reveal", "Right or error"]},
    {"file": "test_text_algorithm", "world": "works", "short": "Text", "title": "Text hiding, through the website's names (Member 2)",
     "summary": "Messages hidden in sentences come back exactly, the visible text never changes, and any damage is caught.",
     "bullets": ["The visible words stay exactly as typed; only invisible characters are added",
                 "Changing or deleting any single hidden character is always caught",
                 "The message survives capital letters, line wrapping and extra text around it"],
     "flow": ["Text + secret", "Hide invisibly", "Edit the text", "Reveal", "Right or error"]},
    {"file": "test_text_steganography_folder", "world": "works", "short": "English & Arabic",
     "title": "Text hiding, English and Arabic (Member 2)",
     "summary": "The same text hiding in English and Arabic sentences, through the text module's own functions.",
     "bullets": ["English and Arabic sentences both carry a hidden message",
                 "Any damaged hidden character gives an error, never a wrong text",
                 "Emoji made of joined characters are kept intact"],
     "flow": ["Sentence + secret", "Hide invisibly", "Damage it", "Reveal", "Right or error"]},
    {"file": "test_extras", "world": "works", "short": "Extras", "title": "Website extras: split, spread, QR, old-label stripping (Member 3)",
     "summary": "The extras on their own: split halves are random noise alone, spread pieces join in any order, old self-destruct labels are stripped.",
     "bullets": ["Each half of a split secret is random noise on its own",
                 "Pieces spread over several pictures join in any order; missing ones are named",
                 "Messages made with the old self-destruct option still read cleanly"],
     "flow": ["Secret", "Split or spread", "Hide in pictures", "Join the pieces", "Message back"]},
    {"file": "test_integration", "world": "works", "short": "Website", "title": "Everything together, through the real website (Members 1 to 4)",
     "summary": "The real website: hide, download, reveal, passwords and wrong-password limits, split and spread pictures, QR, History and Learn.",
     "bullets": ["Hide, download and reveal work end to end, as a user would do it",
                 "After 5 wrong passwords, guessing is paused, even for the right one",
                 "Manual Hide and Reveal never store the secret or the text hiding it"],
     "flow": ["Sign in", "Hide", "Download", "Reveal", "Message or refusal"]},
    {"file": "test_testing_tab", "world": "works", "short": "This tab", "title": "This Testing tab",
     "summary": "This tab itself: live runs, the demos, the numbers and sign-in.",
     "bullets": ["Every test that Python runs is listed here, and reported live",
                 "The damage demo never shows a wrong message; the birthday swap works only without a password",
                 "Every number on this tab comes from the saved result tables"],
     "flow": ["Pick a level", "Run it live", "Report each test", "Same numbers"]},
    {"file": "test_birthday_attack", "world": "broken", "short": "Birthday attack", "title": "Birthday attack: the maths and the collision search",
     "summary": "The birthday-attack formulas and the collision search are correct.",
     "bullets": ["23 people already give a 50% chance of a shared birthday",
                 "Four times more possible check values only doubles the attacker's work",
                 "Real searches find true collisions, within 10% of the predicted effort"],
     "flow": ["Random messages", "Check value", "Spot a repeat", "Count tries", "Matches the maths"]},
    {"file": "test_detect", "world": "broken", "short": "Detectors", "title": "Can it be detected? The detectors on one picture or text",
     "summary": "The checks behind \"Can it be detected?\" find hidden data and leave clean pictures and texts alone.",
     "bullets": ["A clean photo passes; plain last-bit hiding trips the detectors",
                 "Hidden text tricks are caught, while emoji, Arabic and French stay clean",
                 "The censor's wipe destroys a locked message, changing no value by more than 1"],
     "flow": ["Picture or text", "Run detectors", "Verdict", "Wipe it"]},
    {"file": "test_steganalysis", "world": "broken", "short": "Detection experiment", "title": "Detection experiment: the detectors on many photos",
     "summary": "The detectors of the detection experiment give the right answers on photos with a known answer.",
     "bullets": ["RS and SPA estimate how much of a photo hides data, within 6 percentage points",
                 "The chi-square scan finds front-to-back hiding but not the team's scattered changes",
                 "The text scanner flags every hidden-message text and no clean text"],
     "flow": ["Clean photo", "Hide a known amount", "Run detectors", "Right answer"]},
    {"file": "test_ml_steganalysis", "world": "broken", "short": "Machine learning", "title": "Machine-learning steganalysis (SPAM features and an FLD ensemble)",
     "summary": "The machine-learning detector's features and classifier are correct, and it learns to catch hidden data.",
     "bullets": ["A trained detector catches heavy ±1 hiding in photos it never saw",
                 "No detector is ever tested on a photo it learned from",
                 "On pure random noise it can only guess, as it should"],
     "flow": ["Photo tiles", "Hide", "Learn", "Test unseen photos", "Caught or guessing"]},
    {"file": "test_srm_steganalysis", "world": "broken", "short": "Rich model", "title": "Rich-model detector (SRM-lite) and the benchmark of every picture detector",
     "summary": "The rich-model features are built as in the paper, and every detector is compared on the same unseen photos.",
     "bullets": ["Its 4,290 measurements match a slow, hand-checked version exactly",
                 "No detector or alarm threshold ever sees a test photo while learning",
                 "On pure random noise it scores no better than a coin flip"],
     "flow": ["Photo tiles", "Hide", "4,290 measurements", "Learn on others", "Fair score"]},
    {"file": "test_fusion_steganalysis", "world": "broken", "short": "Fusion", "title": "All classic detectors combined by a learned classifier (fusion)",
     "summary": "The learned combination of the 7 detectors learns the right weights and never mixes photos between learning and testing.",
     "bullets": ["The combination learns which detector really sees the hidden data",
                 "One photo's tiles are never in both learning and testing",
                 "Every hidden message fits and changes each value by at most 1"],
     "flow": ["Photo tiles", "Hide", "7 detectors", "Combine scores", "Fair score"]},
    {"file": "test_pooled_steganalysis", "world": "broken", "short": "Many pictures", "title": "Many pictures from one sender, and the message size",
     "summary": "Averaging a detector over many pictures and estimating the message size work on known answers.",
     "bullets": ["Many pictures from one sender reveal faint hiding, as theory predicts",
                 "Size estimates are right for plain hiding; safe ±1 reads near zero",
                 "A leak in pure-black areas is pinned down, and its fix keeps messages readable"],
     "flow": ["Many pictures", "Hide a little", "Score each", "Pool the scores", "Matches theory"]},
    {"file": "test_jpeg_steganalysis", "world": "broken", "short": "JPEG attack", "title": "Attacking the team's JPEG mode (calibration)",
     "summary": "The calibration attack on the team's JPEG mode measures what it should, without unfair covers.",
     "bullets": ["Only four brightness numbers per 8 x 8 square change; colour stays untouched",
                 "Calibration tells every clean JPEG from its twin with a message",
                 "The learning detector is never tested on photos it learned from"],
     "flow": ["Photo", "JPEG mode hide", "Measure the blocks", "Compare with calibration", "Caught"]},
    {"file": "test_text_benchmark", "world": "broken", "short": "Text benchmark", "title": "Text detection benchmark: many languages, eight hiding methods",
     "summary": "Every text hiding method works, and the detection and false-alarm rates are computed on known answers.",
     "bullets": ["Every hiding method hides and reveals a message with no visible change",
                 "The team's own hidden text is always caught, and never in a clean text",
                 "Invisible joiners inside Arabic words slip past the detector: a known gap"],
     "flow": ["Texts in many languages", "Hide 8 ways", "Run the detector", "Caught or missed"]},
    {"file": "test_hardening", "world": "fixed", "short": "Hardening", "title": "Hardening: ±1 changes instead of flips",
     "summary": "With ±1 changes the team's pictures still read back with the unchanged reader, and RS, SPA and WS lose them.",
     "bullets": ["Safe ±1 (random ±1, a few changes turned back into flips) still returns the exact message",
                 "RS, SPA and WS score these pictures clearly lower than flipped ones",
                 "The same values change, still by only 1"],
     "flow": ["Picture + secret", "+1 or -1, not flip", "Run detectors", "Read it back", "Hidden and readable"]},
]
FILE_TITLES = {level["file"]: level["title"] for level in LEVELS}
FILE_SHORT = {level["file"]: level["short"] for level in LEVELS}
FILE_SUMMARY = {level["file"]: level["summary"] for level in LEVELS}
LEVEL_OF = {level["file"]: level for level in LEVELS}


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
            files.append({**_level_fields(path.stem), "file": path.stem, "title": FILE_TITLES.get(path.stem, path.stem),
                          "count": 0, "short": FILE_SHORT.get(path.stem, path.stem), "summary": f"This file cannot be read: {error}",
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
        files.append({**_level_fields(path.stem), "file": path.stem, "title": FILE_TITLES.get(path.stem, path.stem), "count": count,
                      "short": FILE_SHORT.get(path.stem, path.stem), "summary": FILE_SUMMARY.get(path.stem, ""),
                      "doc": (ast.get_docstring(tree) or "").split("\n\n")[0], "classes": classes})
    files.sort(key=lambda f: _rank(f["file"]))
    return {"files": files, "total": total, "worlds": WORLDS}


def _rank(file: str) -> int:
    """Position of a test file in the game (files that are not a level yet come last)."""
    order = list(LEVEL_OF)
    return order.index(file) if file in order else len(order)


def _level_fields(file: str) -> dict:
    """World, bullets and flow diagram of a test file's level (a file without a level gets a plain one)."""
    level = LEVEL_OF.get(file, {})
    return {"world": level.get("world", "works"), "bullets": level.get("bullets", []), "flow": level.get("flow", [])}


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


RUN_TIME_LIMIT = 300      # seconds; the whole suite normally takes about 35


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
        env = {**os.environ, "STEGO_VERIFY_EMAIL": "0", "PYTHONDONTWRITEBYTECODE": "1",
               "STEGO_TEST_ORDER": ",".join(LEVEL_OF)}           # the levels light up in order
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
        if type(error).__name__ == "DependencyError":      # a decoder Member 1's code needs is missing here
            return "unavailable", f"Not tested here: {error}"
        return "rejected", f"{type(error).__name__}: {error}"
    return ("same", "The original message came back.") if got == secret else ("wrong", f"Got {got!r}")


def _picture_bytes(pixels, fmt="PNG", **options) -> bytes:
    from PIL import Image
    buffer = io.BytesIO()
    Image.fromarray(pixels).save(buffer, fmt, **options)
    return buffer.getvalue()


def _thumb(data: bytes, side: int = 260) -> str:
    """A small PNG of a picture file, as a data URL (for the game's animations)."""
    import base64
    from PIL import Image
    with Image.open(io.BytesIO(data)) as picture:
        picture = picture.convert("RGB")
        picture.thumbnail((side, side))
        buffer = io.BytesIO()
        picture.save(buffer, "PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def damage_demo(carrier: str, secret: str, password: str | None, pictures: bool = False) -> dict:
    """Hide a message, then damage the carrier in many ways. The rule being tested:
    the result is always the right message or an error, never a wrong message.
    With pictures=True (the game), every step also carries what the damaged copy looks like: a small
    picture, or the visible sentence and how many invisible characters are left in it."""
    if not secret:
        raise ValueError("Write a message first.")
    if len(secret.encode("utf-8")) > 500:
        raise ValueError("For the demo, keep the message under 500 bytes.")
    steps = []
    if carrier == "text":
        txt = _txt()
        cover = "Hello there, see you at lunch tomorrow."
        stego = txt.hide(cover, secret, password, placement="block")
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
        if pictures:
            steps[-1].update(text=cover, hidden=len(run))
        for title, what, text in damages:
            outcome, detail = _check(lambda t=text: txt.reveal(t, password), secret)
            steps.append({"kind": "damage", "title": title, "what": what, "outcome": outcome, "detail": detail})
            if pictures:
                steps[-1].update(text="".join(ch for ch in text if ch not in txt.SYMBOLS),
                                 hidden=sum(ch in txt.SYMBOLS for ch in text))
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
        if pictures:
            steps[-1].update(image=_thumb(result.image), cover=_thumb(cover))
        for title, what, data in damages:
            outcome, detail = _check(lambda d=data: img.extract(d, password=password).decode("utf-8"), secret)
            steps.append({"kind": "damage", "title": title, "what": what, "outcome": outcome, "detail": detail})
            if pictures:
                steps[-1]["image"] = _thumb(data)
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
# The game: Wendy's fake for a letter the player wrote (cut or padded to the same number of bytes).
FAKE = "Plan cancelled. Stay in your cell tonight and tell the guards everything you know about it."
MAX_LETTER = 80


def wendys_fake(letter: str) -> str:
    """A fake letter with exactly as many UTF-8 bytes as `letter` (the swap must keep the length)."""
    size = len(letter.encode("utf-8"))
    fake = ""
    for word in (FAKE + " " + FAKE).split():
        if len(fake) + len(word) + (1 if fake else 0) > size:
            break
        fake += (" " if fake else "") + word
    fake = (fake or FAKE[:size]).ljust(size, ".")
    if fake == letter:                            # never the same letter as Alice's
        fake = fake[:-1] + ("!" if fake[-1] != "!" else "?")
    return fake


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


def birthday_demo(seed: int = 455, letter: str | None = None) -> dict:
    """The birthday attack, step by step. With `letter` (the game), the harmless message is the one the player
    wrote and the harmful one is Wendy's fake of the same length."""
    txt, img = _txt(), _img()
    rng = random.Random(seed)
    harmless_text, harmful_text = HARMLESS, HARMFUL
    if letter is not None:
        letter = letter.strip()
        if not letter:
            raise ValueError("Write Alice's letter first.")
        if len(letter) > MAX_LETTER:
            raise ValueError(f"Keep Alice's letter under {MAX_LETTER} characters.")
        harmless_text, harmful_text = letter, wendys_fake(letter)
    steps = [{"kind": "info", "title": "Two different messages of the same length",
              "detail": f"Harmless: \"{harmless_text}\"\nHarmful: \"{harmful_text}\"\n"
                        "Each will get a random 8-character reference code, so there are billions of versions of each."}]
    start = time.perf_counter()
    table = {}
    size = 2 ** 17
    for _ in range(size):
        version = _version(harmless_text, rng)
        table[_crc(version)] = version
    tries = size
    while True:
        harmful = _version(harmful_text, rng)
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
    stego = txt.hide(cover, harmless, placement="block")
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

    locked = txt.hide(cover, harmless, "course password", placement="block")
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
    return {"steps": steps, "tries": tries, "seconds": round(seconds, 3), "crc32": f"{_crc(harmless):08x}",
            "letter": harmless_text, "fake": harmful_text}


@bp.post("/api/testing/demo/damage")
def api_damage():
    carrier = request.form.get("carrier", "image")
    secret = request.form.get("message", "")
    password = request.form.get("password") or None
    try:
        return jsonify(ok=True, **damage_demo("text" if carrier == "text" else "image", secret, password,
                                              pictures=request.form.get("pictures") == "1"))
    except ValueError as error:
        return _fail(str(error))


@bp.post("/api/testing/demo/birthday")
def api_birthday():
    letter = request.form.get("message")                  # the game: Alice's letter, written by the player
    try:
        return jsonify(ok=True, **birthday_demo(seed=random.randrange(2 ** 32) if letter is not None else 455, letter=letter))
    except ValueError as error:
        return _fail(str(error))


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


# ------------------------------------------------------------------- the game
@bp.get("/api/testing/game/photos")
def api_game_photos():
    import game
    try:
        return jsonify(ok=True, photos=game.photos(), modes=game.MODES, fills=list(game.FILLS))
    except ValueError as error:
        return _fail(str(error))


@bp.post("/api/testing/game/send")
def api_game_send():
    """One round of the game: Alice hides a letter, Wendy inspects it, Bob reads it if it passes."""
    import game
    form = request.form
    try:
        return jsonify(ok=True, **game.send_letter(form.get("photo", ""), form.get("mode", ""), form.get("fill", ""),
                                                   form.get("secret", ""), form.get("password") or None,
                                                   knows_code=form.get("knows") == "1", seed=random.randrange(2 ** 32)))
    except (ValueError, game.image_stego.StegoError) as error:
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
    ("srm_benchmark.png", "Every picture detector on the same unseen photos: the rich model leads against ±1, WS against flips", "Rich model"),
    ("text_benchmark.png", "Text detection: what each check catches, and its false alarms on normal texts in many languages", "Text detection"),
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
        numbers.append({"key": "capacity", "value": f"{int(capacity['capacity_bytes']):,} B",
                        "label": "fit in a 960 x 720 gallery picture (PNG output)",
                        "note": f"{capacity['percent_of_plain_lsb']}% of what plain LSB could hold"})
    full = {r["method"].split(" (")[0]: r for r in _rows("image_distortion_summary")
            if r["payload_percent_of_capacity"] == "100"}
    team = next((v for k, v in full.items() if k.startswith("texture")), None)
    lsb = next((v for k, v in full.items() if k.startswith("sequential")), None)
    if team and lsb:
        numbers.append({"key": "psnr", "value": f"{float(team['mean_psnr_db']):.1f} dB", "label": "PSNR of a completely full picture (PNG output)",
                        "note": f"plain LSB: {float(lsb['mean_psnr_db']):.1f} dB; above 40 dB nobody can see it"})
    detect = [r for r in _rows("detect_photos") if r["bits_per_colour_value"] == "0.2" and r["detector"] != "Chi-square"]
    caught = {(r["method"], r["detector"]): float(r["caught_at_5_percent_false_alarms"]) for r in detect}
    if caught:
        ours = [v for (m, _), v in caught.items() if m == "Team's method"]
        plain = [v for (m, _), v in caught.items() if m == "Sequential LSB"]
        numbers.append({"key": "caught", "value": f"{min(ours):.0%}–{max(ours):.0%}",
                        "label": "of photos caught by RS / SPA / WS (PNG, last-bit flips, nearly full)",
                        "note": f"plain LSB: {min(plain):.0%}–{max(plain):.0%}"})
    formats = _rows("detect_format")
    if formats:
        stego = [r for r in formats if r["pictures"].startswith("team's method")]
        clean = [r for r in formats if r["pictures"].startswith("clean") and "texts" not in r["pictures"]]
        numbers.append({"key": "header", "value": f"{sum(int(r['flagged']) for r in stego)} / {sum(int(r['count']) for r in stego)}",
                        "label": "Hide pictures given away by the public header, even with a password",
                        "note": f"and {sum(int(r['flagged']) for r in clean)} of {sum(int(r['count']) for r in clean)} "
                                "clean pictures flagged"})
    hardening = {(r["method"], r["detector"]): float(r["auc"]) for r in _rows("hardening_detection")
                 if r["bits_per_colour_value"] == "0.2" and r["detector"] in ("RS analysis", "SPA", "WS")}
    if hardening:
        flips = max(v for (m, _), v in hardening.items() if m != "Safe ±1")
        safe = max(v for (m, _), v in hardening.items() if m == "Safe ±1")
        numbers.append({"key": "hardening", "value": f"{flips:.2f} → {safe:.2f}", "label": "best of RS / SPA / WS: AUC with flips → with safe ±1 (nearly full)",
                        "note": "0.5 = guessing; a learned rich model still does better (see Results)"})
    small = {r["hiding_mode"]: float(r["caught_at_5_percent_false_alarms"]) for r in _rows("jpeg_png_comparison")
             if r["message"] == "10 bytes"}
    jpeg = next((v for k, v in small.items() if k.startswith("JPEG")), None)
    png = next((v for k, v in small.items() if "flips" in k), None)
    if jpeg is not None and png is not None:
        numbers.append({"key": "jpeg", "value": f"{jpeg:.0%} vs {png:.0%}", "label": "caught with a 10-byte message: JPEG mode vs PNG mode",
                        "note": "JPEG: calibration attack; PNG: best of 7 detectors; the price of surviving re-compression"})
    digest = next((r for r in _rows("birthday_digest_sizes") if r["check_value_bits"] == "32"), None)
    attack = next(iter(_rows("birthday_attack_on_project")), None)
    if digest:
        numbers.append({"key": "birthday", "value": f"{float(digest['measured_mean_tries']):,.0f}",
                        "label": "tries for a 32-bit collision (measured)",
                        "note": f"theory {float(digest['theory_mean_tries']):,.0f}; not 4.3 billion"})
    if attack:
        numbers.append({"key": "swap", "value": "Accepted" if attack["text_swap_accepted"] == "True" else "Rejected",
                        "label": "swapped message without a password",
                        "note": "rejected with a password" if attack["locked_text_change_rejected"] == "True" else ""})
    charts = [{"file": name, "caption": caption, "short": short} for name, caption, short in CHARTS
              if (RESULTS / name).exists()]
    return {"numbers": numbers, "charts": charts, "hardening": _hardening()}


def _hardening() -> dict | None:
    """Before and after numbers of the safe ±1 fix (nearly full pictures), for the "Fix it" part's diagram."""
    auc = {(r["method"], r["detector"]): float(r["auc"]) for r in _rows("hardening_detection")
           if r["bits_per_colour_value"] == "0.2"}
    detectors = []
    for name, short in (("RS analysis", "RS"), ("SPA", "SPA"), ("WS", "WS")):
        flips = next((v for (method, detector), v in auc.items() if detector == name and method != "Safe ±1"), None)
        safe = auc.get(("Safe ±1", name))
        if flips is not None and safe is not None:
            detectors.append({"name": short, "flips": flips, "safe": safe})
    works = next((r for r in _rows("hardening_works") if r["bits_per_colour_value"] == "0.2"), None)
    if not detectors or not works:
        return None
    rich = next((r for r in _rows("srm_benchmark") if r["bits_per_colour_value"] == "0.2"
                 and r["method"] == "Team's method (safe ±1)" and r["detector"] == "SRM-lite ensemble"), None)
    return {"detectors": detectors, "pictures": int(works["pictures"]),
            # caught: the share of letters caught when the threshold lets 5% of the clean test photos be flagged
            "rich_model": {"auc": float(rich["auc"]), "caught": float(rich["caught_5pct_test_threshold"])} if rich else None,
            "refused_simple": int(works["refused_simple_plus_minus"]), "refused_safe": int(works["refused_safe_plus_minus"]),
            "turned_back": float(works["share_of_changes_turned_back_into_flips"])}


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
