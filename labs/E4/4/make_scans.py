"""Draws "scans" of the invoices: a small tilt, noise and blur. Already done, needed only to change the scans.

Usage: uv run --with pillow python E4/4/make_scans.py
"""
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).parent
FONT = next(p for p in ["C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"] if Path(p).exists())
random.seed(7)
(HERE / "scans").mkdir(exist_ok=True)
for index, invoice in enumerate(json.loads((HERE.parent / "invoices.json").read_text(encoding="utf-8")), 1):
    page = Image.new("L", (1000, 90 + 46 * len(invoice["text"].splitlines())), 244)
    ImageDraw.Draw(page).multiline_text((50, 40), invoice["text"], font=ImageFont.truetype(FONT, 25), fill=50, spacing=17)
    page = page.rotate(random.uniform(-1.5, 1.5), fillcolor=244, resample=Image.BICUBIC)
    pixels = page.load()
    for _ in range(page.width * page.height // 60):
        x, y = random.randrange(page.width), random.randrange(page.height)
        pixels[x, y] = random.choice([90, 150, 200])
    page = page.filter(ImageFilter.GaussianBlur(0.9)).resize((page.width * 7 // 10, page.height * 7 // 10))
    page.save(HERE / "scans" / f"{index:02}.jpg", quality=45)
