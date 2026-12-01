"""Make a new picture to hide a message in: from a text prompt, or a random surprise.

Engines (STEGO_IMAGE_ENGINE, or ENGINE= in data/image.env; default "auto"):
  openai        OpenAI image API. Needs OPENAI_API_KEY (environment or data/image.env). Model: STEGO_IMAGE_MODEL
                (default gpt-image-1).
  pollinations  Free public AI image service, no key needed (https://image.pollinations.ai).
  local         Made on this computer from random noise and colour (no AI, no network). Always works.
  auto          openai if a key is set, otherwise pollinations; if the AI service cannot be reached the picture is
                made with "local" instead and the website says so.

Privacy: with an AI engine the prompt is sent to that service. The picture itself is never stored on the server
(it is returned to the browser and forgotten) and is made with a fresh random seed that is not kept, so nobody can
make the same picture again from the prompt. That matters: an original that others can reproduce is as useless as a
public gallery picture, because they could compare it with the finished one.

Every picture gets a little film grain after it is made. AI pictures are often very smooth, and smooth areas show
changes more easily than natural camera noise does.
"""
from __future__ import annotations

import base64
import colorsys
import io
import json
import os
import re
import secrets
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError

import image_stego as img

DATA = Path(os.environ.get("STEGO_DATA_DIR", str(Path(__file__).resolve().parent / "data"))).resolve()
ENV_FILE = DATA / "image.env"
KEYS = ("ENGINE", "OPENAI_API_KEY", "POLLINATIONS_TOKEN")

MAX_PROMPT = 300
MAX_DOWNLOAD = 20 * 1024 * 1024
TIMEOUT = 60

# (id, name, width, height). Every side is a multiple of 8 so the hiding code uses a whole number of 8x8 tiles.
SIZES = [
    ("small", "Small", 640, 480),
    ("standard", "Standard", 960, 720),
    ("large", "Large", 1280, 960),
    ("wide", "Wide", 1280, 720),
    ("square", "Square", 1024, 1024),
    ("hd", "Full HD", 1920, 1080),
]
# (id, name, bytes you want to be able to hide; None = as much as possible)
CAPACITIES = [
    ("note", "A short note", 1024),
    ("paragraph", "A few paragraphs", 5 * 1024),
    ("page", "A long text", 20 * 1024),
    ("document", "A big document", 50 * 1024),
    ("max", "As much as possible", None),
]


class GenError(Exception):
    """Message is safe to show to the user."""


class Busy(GenError):
    """The AI service is fine but asks us to wait (free plans allow one picture every so many seconds)."""

    def __init__(self, seconds: int):
        self.seconds = max(5, min(int(seconds), 600))
        super().__init__(f"The AI is busy. Try again in about {self.seconds} seconds.")


def _busy(exc: urllib.error.HTTPError) -> Busy | None:
    """A Busy for a 'too many requests' answer (429, or Pollinations' 402 FREE_LIMIT), else None."""
    if exc.code not in (402, 429):
        return None
    try:
        body = exc.read(4096).decode("utf-8", "replace")
    except OSError:
        body = ""
    if exc.code == 402 and "limit" not in body.lower():
        return None                                   # a real payment problem, not a wait
    m = re.search(r"[Rr]etry after (\d+)", body)
    wait = exc.headers.get("Retry-After", "") if exc.headers else ""
    return Busy(int(m.group(1)) if m else int(wait) if wait.isdigit() else 45)


# ------------------------------------------------------------------ settings
def config() -> dict:
    cfg = {"ENGINE": os.environ.get("STEGO_IMAGE_ENGINE", ""), "OPENAI_API_KEY": os.environ.get("OPENAI_API_KEY", ""),
           "POLLINATIONS_TOKEN": os.environ.get("POLLINATIONS_TOKEN", "")}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if k in KEYS and not cfg[k]:
                cfg[k] = v
    cfg["ENGINE"] = (cfg["ENGINE"] or "auto").lower()
    if cfg["ENGINE"] not in ("auto", "openai", "pollinations", "local"):
        cfg["ENGINE"] = "auto"
    return cfg


def engine_order(cfg: dict | None = None) -> list[str]:
    """The AI engines to try, in order (empty = make it locally)."""
    cfg = cfg or config()
    e = cfg["ENGINE"]
    if e == "local":
        return []
    if e == "openai":
        return ["openai"] if cfg["OPENAI_API_KEY"] else []
    if e == "pollinations":
        return ["pollinations"]
    return (["openai"] if cfg["OPENAI_API_KEY"] else []) + ["pollinations"]


# ------------------------------------------------------------------ the choices shown to the user
@lru_cache(maxsize=None)
def capacities(width: int, height: int) -> dict:
    """What a picture of this size can hide (with a password), as PNG and as WhatsApp-safe JPEG.

    The hiding code uses half of the 8x8 tiles whatever the picture shows, so a flat picture of the same size has
    exactly the same capacity as any colour photo of that size. (Not pure grey: a black-and-white picture keeps one
    value per pixel instead of three, so it holds a third as much.)
    """
    buf = io.BytesIO()
    Image.new("RGB", (width, height), (127, 128, 129)).save(buf, "PNG")
    flat = buf.getvalue()
    return {"png": img.capacity(flat, "PNG", encrypted=True).max_message_bytes,
            "jpeg": img.capacity(flat, "JPEG", encrypted=True, max_side=img.MESSENGER_MAX_SIDE).max_message_bytes}


def options() -> dict:
    cfg = config()
    order = engine_order(cfg)
    return {
        "sizes": [{"id": i, "name": n, "width": w, "height": h, **{f"{k}_capacity": v for k, v in capacities(w, h).items()}}
                  for i, n, w, h in SIZES],
        "capacities": [{"id": i, "name": n, "bytes": b} for i, n, b in CAPACITIES],
        "engine": order[0] if order else "local",
        "sends_prompt": bool(order),
    }


def smallest_size_for(target: int | None) -> str:
    """Id of the smallest size whose PNG capacity reaches `target` bytes (None = the biggest size)."""
    ranked = sorted(SIZES, key=lambda s: capacities(s[2], s[3])["png"])
    if target is None:
        return ranked[-1][0]
    return next((s[0] for s in ranked if capacities(s[2], s[3])["png"] >= target), ranked[-1][0])


def size_by_id(size_id: str):
    return next((s for s in SIZES if s[0] == size_id), None)


def capacity_by_id(cap_id: str):
    return next((c for c in CAPACITIES if c[0] == cap_id), None)


# ------------------------------------------------------------------ random prompts
_SUBJECTS = ["a quiet harbour at dawn", "a mountain lake in autumn", "a field of wildflowers after rain", "a neon-lit street at night",
             "a desert canyon at sunset", "a foggy pine forest", "a cosy reading corner with warm light", "a rocky coast with crashing waves",
             "an old stone bridge in a village", "a snowy cabin under the northern lights", "a bustling market with colourful stalls",
             "a tropical beach with palm trees", "a rooftop garden above a city", "a lighthouse in a storm", "a vineyard in golden evening light",
             "an ancient library with tall shelves", "a calm river through a green valley", "a paper-lantern festival at dusk"]
_STYLES = ["photograph, natural light", "soft watercolour painting", "detailed oil painting", "cinematic photograph, shallow depth of field",
           "impressionist painting", "vivid digital illustration", "35mm film photograph", "moody atmospheric photograph"]


def random_prompt() -> str:
    return f"{secrets.choice(_SUBJECTS)}, {secrets.choice(_STYLES)}"


def clean_prompt(text: str) -> str:
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", text or "")
    return re.sub(r"\s+", " ", text).strip()[:MAX_PROMPT]


# ------------------------------------------------------------------ engines
def _read(resp) -> bytes:
    data = resp.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        raise GenError("The image service sent something too large.")
    return data


def _openai(prompt: str, width: int, height: int, key: str) -> bytes:
    ratio = width / height
    size = "1536x1024" if ratio > 1.2 else "1024x1536" if ratio < 0.83 else "1024x1024"
    body = json.dumps({"model": os.environ.get("STEGO_IMAGE_MODEL", "gpt-image-1"), "prompt": prompt, "size": size, "n": 1}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/images/generations", data=body, method="POST",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT * 2) as resp:
            payload = json.loads(_read(resp))
        return base64.b64decode(payload["data"][0]["b64_json"])
    except GenError:
        raise
    except urllib.error.HTTPError as exc:
        raise (_busy(exc) or GenError(f"OpenAI image service failed: HTTP {exc.code}")) from None
    except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        raise GenError(f"OpenAI image service failed: {type(exc).__name__}") from None


def _pollinations(prompt: str, width: int, height: int, token: str = "") -> bytes:
    k = min(1.0, 1024 / max(width, height))     # ask for at most 1024 px on the long side; it is resized afterwards
    gw, gh = max(256, round(width * k / 16) * 16), max(256, round(height * k / 16) * 16)
    url = (f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt, safe='')}"
           f"?width={gw}&height={gh}&seed={secrets.randbelow(2**31)}&nologo=true&model=flux")
    headers = {"User-Agent": "StegoStudio/1.0"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT) as resp:
            if not resp.headers.get("Content-Type", "").startswith("image/"):
                raise GenError("The image service did not return a picture.")
            return _read(resp)
    except GenError:
        raise
    except urllib.error.HTTPError as exc:
        raise (_busy(exc) or GenError(f"Image service failed: HTTP {exc.code}")) from None
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise GenError(f"Image service failed: {type(exc).__name__}") from None


_THEMES = [  # keywords -> (hue centre, hue spread, saturation, brightness)
    (("ocean", "sea", "water", "lake", "river", "harbour", "harbor", "coast", "wave", "beach", "sky", "blue"), (0.56, 0.05, 0.65, 0.8)),
    (("sunset", "sunrise", "dawn", "desert", "fire", "warm", "autumn", "golden", "orange", "canyon"), (0.06, 0.05, 0.75, 0.9)),
    (("forest", "jungle", "green", "grass", "garden", "valley", "pine", "field", "meadow"), (0.32, 0.06, 0.6, 0.65)),
    (("night", "space", "galaxy", "neon", "city", "star", "aurora", "northern lights"), (0.74, 0.1, 0.7, 0.55)),
    (("flower", "rose", "pink", "blossom", "spring", "wildflower"), (0.93, 0.05, 0.5, 0.9)),
    (("snow", "ice", "winter", "glacier", "fog", "mist", "cloud"), (0.55, 0.03, 0.18, 0.92)),
]


def _theme(prompt: str, rng) -> tuple:
    low = prompt.lower()
    for words, theme in _THEMES:
        if any(w in low for w in words):
            return theme
    return (float(rng.random()), 0.08, 0.6, 0.8)


def _local(prompt: str, width: int, height: int) -> Image.Image:
    """Random abstract picture: layered smooth noise coloured by a palette, soft glows, and fine texture."""
    rng = np.random.default_rng(int.from_bytes(os.urandom(8), "big"))
    hue, spread, sat, val = _theme(prompt, rng)

    def noise(cell: int) -> np.ndarray:
        small = rng.random((max(2, height // cell + 2), max(2, width // cell + 2))).astype(np.float32)
        big = Image.fromarray((small * 255).astype(np.uint8)).resize((width, height), Image.BICUBIC)
        return np.asarray(big, np.float32) / 255.0

    field = 0.42 * noise(300) + 0.26 * noise(110) + 0.16 * noise(40) + 0.1 * noise(14) + 0.06 * noise(5)
    field = (field - field.min()) / max(1e-6, float(field.max() - field.min()))
    stops = []
    for i in range(5):
        h = (hue + (i - 2) * spread + float(rng.normal(0, spread / 3))) % 1.0
        s = float(np.clip(sat + rng.normal(0, 0.1), 0.05, 1))
        v = float(np.clip(val * (0.45 + 0.55 * i / 4) + rng.normal(0, 0.05), 0.08, 1))
        stops.append(colorsys.hsv_to_rgb(h, s, v))
    xs = np.linspace(0, 1, len(stops))
    rgb = np.stack([np.interp(field, xs, [c[ch] for c in stops]) for ch in range(3)], axis=-1).astype(np.float32)

    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    for _ in range(int(rng.integers(2, 5))):                      # soft glows
        cx, cy = rng.random() * width, rng.random() * height
        r = (0.15 + 0.3 * rng.random()) * max(width, height)
        glow = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * (r / 2) ** 2)))[..., None]
        tint = np.array(colorsys.hsv_to_rgb(float((hue + rng.normal(0, spread)) % 1.0), 0.3, 1.0), np.float32)
        rgb = rgb * (1 - 0.35 * glow) + tint * 0.35 * glow
    vignette = 1 - 0.28 * (((xx / width - 0.5) ** 2 + (yy / height - 0.5) ** 2) * 2)[..., None]
    rgb = np.clip(rgb * vignette, 0, 1)
    return Image.fromarray((rgb * 255 + 0.5).astype(np.uint8), "RGB")


# ------------------------------------------------------------------ finishing
def _finish(source: Image.Image | bytes, width: int, height: int) -> bytes:
    """Exact size, plain RGB, a little grain, as PNG bytes."""
    if isinstance(source, bytes):
        try:
            im = Image.open(io.BytesIO(source))
            if im.width * im.height > 40_000_000:
                raise GenError("The image service sent a picture that is too large.")
            im.load()
        except (UnidentifiedImageError, OSError):
            raise GenError("The image service did not return a readable picture.") from None
    else:
        im = source
    im = im.convert("RGB")
    if im.size != (width, height):
        im = im.resize((width, height), Image.LANCZOS)
    rng = np.random.default_rng(int.from_bytes(os.urandom(8), "big"))
    a = np.asarray(im, np.float32) + rng.normal(0, 1.4, (height, width, 1)).astype(np.float32) + rng.normal(0, 0.6, (height, width, 3)).astype(np.float32)
    im = Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), "RGB")
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


@dataclass
class Generated:
    png: bytes
    engine: str          # openai, pollinations or local
    prompt: str          # what was used (a random one if the user wrote nothing)
    note: str = ""       # something to tell the user, e.g. that the AI service was not reachable


def generate(prompt: str, width: int, height: int) -> Generated:
    cfg = config()
    prompt = clean_prompt(prompt) or random_prompt()
    order = engine_order(cfg)
    busy = None
    for name in order:
        try:
            raw = (_openai(prompt, width, height, cfg["OPENAI_API_KEY"]) if name == "openai"
                   else _pollinations(prompt, width, height, cfg["POLLINATIONS_TOKEN"]))
            return Generated(_finish(raw, width, height), name, prompt)
        except Busy as exc:
            busy = busy if busy and busy.seconds <= exc.seconds else exc
        except GenError:
            continue
    if busy:
        raise busy          # the user asked for an AI picture: ask them to wait, not hand them noise
    if order:
        note = "The AI image service could not be reached, so a random abstract picture was made on the server instead."
    elif cfg["ENGINE"] == "openai":
        note = "No OpenAI key is set on this server, so a random abstract picture was made on the server instead."
    else:
        note = ""
    return Generated(_finish(_local(prompt, width, height), width, height), "local", prompt, note)
