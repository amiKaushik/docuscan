"""Generate sample documents used by the test suite and for manual testing.

Creates, inside tests/samples/:
    printed.png      - clean printed text image
    blurry.png       - the same image, blurred (exercises preprocessing)
    rotated.png      - the same image rotated 4 degrees (exercises deskew)
    digital.pdf      - a normal PDF that already contains selectable text
    scanned.pdf      - an image-only PDF (every page must be OCR'd)
    mixed.pdf        - page 1 has real text, page 2 is a scanned image

Run directly:
    python tests/make_samples.py
"""
from __future__ import annotations

from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

SAMPLES_DIR = Path(__file__).resolve().parent / "samples"

FONT_CANDIDATES = [
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
]

LINES = [
    "DocuScan sample document",
    "Invoice Number: 2026-0042",
    "Date: 31 December 2026",
    "Customer: Ada Lovelace",
    "Total amount due: $1,250.00",
    "Thank you for your business.",
]


def _font(size: int = 32) -> ImageFont.ImageFont:
    for candidate in FONT_CANDIDATES:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _draw_text_image(rotate: float = 0.0) -> Image.Image:
    """A white page with six lines of black text, optionally rotated."""
    image = Image.new("RGB", (1000, 420), "white")
    draw = ImageDraw.Draw(image)
    font = _font(32)
    y = 40
    for line in LINES:
        draw.text((50, y), line, font=font, fill="black")
        y += 60
    if rotate:
        image = image.rotate(rotate, expand=True, fillcolor="white")
    return image


def _save_image(image: Image.Image, name: str) -> Path:
    path = SAMPLES_DIR / name
    image.save(path)
    return path


def _embed_image_pdf(image_path: Path, output: Path, pages: int = 1) -> Path:
    """Create an image-only PDF (the 'scanned document' case)."""
    document = pymupdf.open()
    for _ in range(pages):
        page = document.new_page(width=792, height=612)
        page.insert_image(page.rect, filename=str(image_path))
    document.save(output)
    document.close()
    return output


def _text_pdf(output: Path) -> Path:
    """Create a normal PDF whose text layer is genuinely selectable."""
    pdf_canvas = canvas.Canvas(str(output), pagesize=A4)
    y = 760
    for line in LINES:
        pdf_canvas.drawString(72, y, line)
        y -= 34
    pdf_canvas.save()
    return output


def generate() -> dict[str, Path]:
    """Build all samples and return a name -> path mapping."""
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

    printed = _save_image(_draw_text_image(), "printed.png")
    blurry = _save_image(
        _draw_text_image().filter(ImageFilter.GaussianBlur(1.6)), "blurry.png"
    )
    rotated = _save_image(_draw_text_image(rotate=4.0), "rotated.png")

    digital = _text_pdf(SAMPLES_DIR / "digital.pdf")
    scanned = _embed_image_pdf(printed, SAMPLES_DIR / "scanned.pdf", pages=2)

    # Mixed PDF: real text on page 1, a scanned image on page 2.
    mixed = pymupdf.open()
    page_one = mixed.new_page(width=A4[0], height=A4[1])
    y = 760
    for line in LINES[:3]:
        page_one.insert_text((72, y), line, fontsize=13)
        y -= 30
    page_two = mixed.new_page(width=792, height=612)
    page_two.insert_image(page_two.rect, filename=str(printed))
    mixed.save(SAMPLES_DIR / "mixed.pdf")
    mixed.close()

    return {
        "printed": printed,
        "blurry": blurry,
        "rotated": rotated,
        "digital": digital,
        "scanned": scanned,
        "mixed": SAMPLES_DIR / "mixed.pdf",
    }


if __name__ == "__main__":
    for name, path in generate().items():
        print(f"{name:8s} -> {path}")