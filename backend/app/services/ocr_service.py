"""Tesseract wrapper: text extraction, confidence and timeouts."""
from __future__ import annotations

import os
import shutil
from dataclasses import dataclass

import numpy as np
import pytesseract
from PIL import Image
from pytesseract import Output

from app.config import OCR_TIMEOUT_SECONDS, TESSERACT_CMD, TESSERACT_LANG

# --oem 1 = LSTM engine only (what tessdata/tessdata_fast support)
# --psm 3 = fully automatic page segmentation (a normal document page)
TESSERACT_CONFIG = "--oem 1 --psm 3"

# OpenCV/PIL give us an "L" (grayscale) array; that is the common case.
_INPUT_MODE = {"auto": "L"}


@dataclass
class OCRResult:
    text: str
    confidence: float | None
    language: str


def _resolve_tesseract_cmd(cmd: str) -> str | None:
    """Resolve a tesseract command to an existing executable path."""
    if os.path.isabs(cmd) or os.sep in cmd or (os.altsep and os.altsep in cmd):
        return cmd if os.path.exists(cmd) else None
    return shutil.which(cmd)


def tesseract_available(cmd: str | None = None) -> bool:
    return _resolve_tesseract_cmd(cmd or TESSERACT_CMD) is not None


def _to_pil(image: np.ndarray) -> Image.Image:
    if image.ndim == 2:
        return Image.fromarray(image, mode=_INPUT_MODE["auto"])
    if image.ndim == 3:
        if image.shape[2] == 4:
            return Image.fromarray(image, mode="RGBA")
        return Image.fromarray(image, mode="RGB")
    raise ValueError(f"Unsupported image shape: {image.shape}")


class OCREngine:
    """Thin wrapper around Tesseract with confidence and timeout reporting."""

    def __init__(
        self,
        language: str | None = None,
        cmd: str | None = None,
        timeout: int | None = None,
    ):
        self.language = language or TESSERACT_LANG
        self.cmd = cmd or TESSERACT_CMD
        self.timeout = timeout or OCR_TIMEOUT_SECONDS
        resolved = _resolve_tesseract_cmd(self.cmd)
        if resolved:
            pytesseract.pytesseract.tesseract_cmd = resolved

    def available(self) -> bool:
        return _resolve_tesseract_cmd(self.cmd) is not None

    def languages(self) -> list[str]:
        """Language codes installed on this machine (e.g. ['eng', 'ben'])."""
        if not self.available():
            return []
        try:
            return sorted(pytesseract.get_languages(config=""))
        except Exception:
            return []

    def extract(self, image: np.ndarray, language: str | None = None) -> OCRResult:
        """Run OCR on a grayscale (or RGB/RGBA) numpy image."""
        lang = self._pick_language(language)
        pil_image = _to_pil(image)
        text = pytesseract.image_to_string(
            pil_image,
            lang=lang,
            config=TESSERACT_CONFIG,
            timeout=self.timeout,
        ).strip()
        return OCRResult(
            text=text,
            confidence=self._mean_confidence(pil_image, lang),
            language=lang,
        )

    def _pick_language(self, requested: str | None) -> str:
        """Fall back to English if the requested language data is missing."""
        lang = (requested or self.language).strip()
        if not lang or lang == self.language:
            return self.language
        available = self.languages()
        if not available or lang.split("+")[0] in available:
            return lang
        return self.language

    def _mean_confidence(self, pil_image: Image.Image, lang: str) -> float | None:
        """Mean confidence of all recognised words (0-100), if available."""
        try:
            data = pytesseract.image_to_data(
                pil_image,
                lang=lang,
                config=TESSERACT_CONFIG,
                output_type=Output.DICT,
                timeout=self.timeout,
            )
            values: list[float] = []
            for value in data.get("conf", []):
                try:
                    score = float(value)
                except (TypeError, ValueError):
                    continue
                if score >= 0:  # Tesseract reports -1 for non-text blocks
                    values.append(score)
            if not values:
                return None
            return round(sum(values) / len(values), 1)
        except Exception:
            return None