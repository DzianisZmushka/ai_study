"""Turns the documents of your generator (P1.2) into "scans" of three qualities. The same seed, the same picture.

Usage: uv run python P1/7/scans.py [n]     12 documents, 36 pictures in P1/data/scans. No model, no Tesseract, a few seconds.
good: an office scanner. medium: a phone or a fax. bad: small, crooked, uneven light, a stamp over the sums.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

P1 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P1.parent), str(P1 / "3")]
from run import FONTS, load  # noqa: E402

SCANS = P1 / "data" / "scans"
FIRST = 500  # not the documents of the development set (0-39) and not the test ones (1000 and further)
LEVELS = {  # tilt in degrees, scale of the page, blur, noise, shadow, quality of JPEG, stamp
    "good": (0.4, 0.9, 0.4, 4, 0, 85, False),
    "medium": (1.2, 0.62, 0.7, 9, 60, 50, False),
    "bad": (2.0, 0.5, 0.75, 13, 100, 35, True),
}


def seeds(n: int) -> range:
    return range(FIRST, FIRST + n)


def draw(text: str, level: str, seed: int) -> Image.Image:
    tilt, scale, blur, noise, shadow, _, stamp = LEVELS[level]
    rng = np.random.default_rng([seed, list(LEVELS).index(level)])
    font = next((f for f in FONTS if Path(f).exists()), None)
    if font is None:
        raise SystemExit("Не найден шрифт с русскими буквами: добавь путь к своему .ttf в список FONTS в P1/3/run.py")
    lines = text.splitlines()
    page = Image.new("L", (1240, 140 + 44 * len(lines)), 250)
    pen = ImageDraw.Draw(page)
    for i, line in enumerate(lines):
        pen.text((70, 60 + 44 * i), line, font=ImageFont.truetype(font, 25), fill=45)
    if stamp:  # a round stamp near the last lines, where the sums are
        x, y = 330 + int(rng.integers(0, 120)), page.height - 130
        for r in (92, 84):
            pen.ellipse((x - r, y - r, x + r, y + r), outline=120, width=3)
        pen.text((x, y), "ОПЛАЧЕНО", font=ImageFont.truetype(font, 24), fill=120, anchor="mm")
    page = page.rotate(rng.uniform(-tilt, tilt), fillcolor=250, resample=Image.Resampling.BICUBIC)
    page = page.resize((int(page.width * scale), int(page.height * scale)), Image.Resampling.BILINEAR)
    pixels = np.asarray(page.filter(ImageFilter.GaussianBlur(blur)), dtype=float)
    pixels = pixels - np.linspace(0, shadow, pixels.shape[1]) + rng.normal(0, noise, pixels.shape)
    return Image.fromarray(pixels.clip(0, 255).astype("uint8"))


if __name__ == "__main__":
    n = next((int(a) for a in sys.argv[1:] if a.isdigit()), 12)
    generator = load(2)
    SCANS.mkdir(parents=True, exist_ok=True)
    for seed in seeds(n):
        doc = generator.make(seed)
        for level in LEVELS:
            draw(doc["text"], level, seed).save(SCANS / f"{doc['id']}-{level}.jpg", quality=LEVELS[level][5])
    print(f"{n * len(LEVELS)} картинок в {SCANS}")
