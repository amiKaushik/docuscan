"""Self-check for the OCR path: generate an image, OCR it, print the result.

Run from the backend/ directory:
    python tests/smoke_ocr.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw, ImageFont

from app.services.image_service import process_image
from app.services.ocr_service import OCREngine

FONTS = [
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
]

LINES = [
    "DocuScan OCR self-check",
    "Invoice Number: 2026-0042",
    "Total amount due: $1,250.00",
]


def _font(size: int = 34) -> ImageFont.ImageFont:
    for candidate in FONTS:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def main() -> int:
    engine = OCREngine()
    print(f"Tesseract available: {engine.available()}")
    if not engine.available():
        print("FAIL: tesseract not found. Activate the env: conda activate docuscan")
        return 1
    print(f"Languages installed: {len(engine.languages())} (eng present: "
          f"{'eng' in engine.languages()})")

    image = Image.new("RGB", (900, 240), "white")
    draw = ImageDraw.Draw(image)
    font = _font()
    y = 30
    for line in LINES:
        draw.text((30, y), line, font=font, fill="black")
        y += 65

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "smoke.png"
        image.save(path)
        result = process_image(path, engine=engine)

    print(f"Method: {result.method}")
    print(f"Characters: {result.char_count}")
    print(f"Confidence: {result.confidence}")
    print("---- extracted text ----")
    print(result.text)
    print("------------------------")

    if "DocuScan" in result.text and result.char_count > 40:
        print("PASS: OCR pipeline works end to end.")
        return 0
    print("FAIL: expected text was not recognised.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())