"""Build the 10 built-in gallery pictures from real photos (family, animals, nature, food, travel).

Run once:  python tools/make_gallery.py   (needs internet)

The photos come from Unsplash through Lorem Picsum (https://picsum.photos), under the Unsplash License:
free to use, no attribution required. Credits are written to static/gallery/CREDITS.md anyway.
Each photo is cropped to 960x720 and stored as PNG, with a 320x240 thumbnail.
Real camera photos have natural texture, which is where the image algorithm hides data best.
"""
from __future__ import annotations

import io
import json
import urllib.request
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "static" / "gallery"
W, H = 960, 720

# (file stem, name shown on the website, Lorem Picsum photo id)
PHOTOS = [
    ("beach", "Beach walk", 1001),
    ("family", "Mother and daughter", 838),
    ("puppy", "Puppy", 237),
    ("fjord", "Fjord", 1015),
    ("tulips", "Tulips", 696),
    ("fawn", "Fawn", 1003),
    ("pug", "Pug", 1025),
    ("strawberries", "Strawberries", 1080),
    ("friends", "Friend and dog", 1012),
    ("castle", "Castle trip", 1040),
]


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "stego-studio-gallery"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in list(OUT.glob("*.png")):
        old.unlink()
    index, credits = [], ["# Gallery photo credits", "",
                          "All photos are from Unsplash (Unsplash License), fetched through Lorem Picsum.", ""]
    for i, (stem, name, pid) in enumerate(PHOTOS, 1):
        im = Image.open(io.BytesIO(fetch(f"https://picsum.photos/id/{pid}/{W}/{H}"))).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        file = f"{i:02d}-{stem}.png"
        im.save(OUT / file, optimize=True)
        im.resize((320, 240), Image.LANCZOS).save(OUT / f"thumb-{file}", optimize=True)
        index.append({"id": i, "name": name, "file": file, "thumb": f"thumb-{file}", "width": W, "height": H})
        info = json.loads(fetch(f"https://picsum.photos/id/{pid}/info"))
        credits.append(f"- {file}: {name}, photo by {info['author']} ({info['url']})")
        print("wrote", file)
    (OUT / "index.json").write_text(json.dumps(index, indent=2))
    (OUT / "CREDITS.md").write_text("\n".join(credits) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
