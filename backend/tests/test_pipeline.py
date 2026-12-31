"""End-to-end checks for the hybrid extraction pipeline.

Run from the backend/ directory:
    python tests/test_pipeline.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# Allow running the file directly from the backend directory.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.image_service import process_image
from app.services.ocr_service import OCREngine
from app.services.pdf_service import process_pdf
from tests.make_samples import generate


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    engine = OCREngine()
    _assert(engine.available(), "Tesseract is not available - activate the env first.")
    paths = generate()

    # 1. Clean printed image -> OCR
    image = process_image(paths["printed"], engine=engine)
    _assert("DocuScan" in image.text, f"printed.png OCR failed: {image.text!r}")
    _assert(image.confidence and image.confidence > 70, "confidence unexpectedly low")
    print(f"printed.png   -> OCR {image.char_count} chars, confidence {image.confidence}")

    # 2. Blurry image -> OCR still finds the text
    blurry = process_image(paths["blurry"], engine=engine)
    _assert("Invoice" in blurry.text or "DocuScan" in blurry.text, "blurry OCR failed")
    print(f"blurry.png    -> OCR {blurry.char_count} chars, confidence {blurry.confidence}")

    # 3. Rotated image -> deskew applied, text still recognised
    rotated = process_image(paths["rotated"], engine=engine)
    _assert("DocuScan" in rotated.text, "rotated OCR failed")
    print(f"rotated.png   -> OCR {rotated.char_count} chars, confidence {rotated.confidence}")

    # 4. Digital PDF -> direct text extraction on every page (no OCR)
    digital = process_pdf(paths["digital"], engine=engine)
    _assert(all(page.method == "PDF_TEXT" for page in digital), "digital PDF used OCR")
    _assert("Invoice Number" in digital[0].text, "digital PDF text missing")
    print(f"digital.pdf   -> {len(digital)} page(s), methods {[p.method for p in digital]}")

    # 5. Scanned PDF -> OCR on every page
    scanned = process_pdf(paths["scanned"], engine=engine)
    _assert(all(page.method == "OCR" for page in scanned), "scanned PDF used PDF_TEXT")
    _assert("DocuScan" in scanned[0].text, "scanned PDF OCR failed")
    print(f"scanned.pdf   -> {len(scanned)} page(s), methods {[p.method for p in scanned]}")

    # 6. Mixed PDF -> page 1 direct text, page 2 OCR (the whole point of the project)
    mixed = process_pdf(paths["mixed"], engine=engine)
    _assert(mixed[0].method == "PDF_TEXT", "mixed page 1 should be PDF_TEXT")
    _assert(mixed[1].method == "OCR", "mixed page 2 should be OCR")
    _assert("DocuScan" in mixed[1].text, "mixed page 2 OCR failed")
    print(f"mixed.pdf     -> methods {[p.method for p in mixed]}")

    print("\nAll pipeline checks passed.")


if __name__ == "__main__":
    main()