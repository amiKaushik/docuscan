"""Image file -> extracted text."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from app.services.ocr_service import OCREngine
from app.utils.preprocessing import preprocess_image


@dataclass
class ImageExtraction:
    text: str
    confidence: float | None
    method: str = "OCR"
    char_count: int = 0
    width: int = 0
    height: int = 0


def process_image(
    path: str | Path,
    *,
    engine: OCREngine | None = None,
    language: str | None = None,
    enhance: bool = True,
) -> ImageExtraction:
    """Load, validate, preprocess and OCR a single image file."""
    with Image.open(path) as image:
        image.verify()  # raises if the file is corrupt

    with Image.open(path) as image:
        rgb = image.convert("RGB")
        width, height = rgb.size
        array = np.array(rgb)

    gray = preprocess_image(array, enhance=enhance).image
    engine = engine or OCREngine()
    result = engine.extract(gray, language=language)

    return ImageExtraction(
        text=result.text,
        confidence=result.confidence,
        method="OCR",
        char_count=len(result.text),
        width=width,
        height=height,
    )