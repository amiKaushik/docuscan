"""Hybrid PDF extraction: digital text where it exists, OCR where it does not."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from fastapi import HTTPException

from app.config import MAX_PAGES, MIN_TEXT_CHARS, OCR_RENDER_ZOOM
from app.services.ocr_service import OCREngine
from app.utils.preprocessing import preprocess_image


@dataclass
class PageExtraction:
    page_number: int
    method: str  # "PDF_TEXT" or "OCR"
    text: str
    confidence: float | None
    char_count: int
    angle: float = 0.0


def has_usable_text(text: str) -> bool:
    """Decide whether a PDF page already contains selectable, useful text.

    A page that only carries a footer or a page number is treated as scanned,
    so the OCR path takes over instead of returning junk.
    """
    cleaned = (text or "").strip()
    if len(cleaned) < MIN_TEXT_CHARS:
        return False
    alphanumeric = sum(char.isalnum() for char in cleaned)
    return alphanumeric >= MIN_TEXT_CHARS * 0.5


def _render_page(page: pymupdf.Page) -> np.ndarray:
    """Render a PDF page to a numpy image array (samples are RGB)."""
    pixmap = page.get_pixmap(
        matrix=pymupdf.Matrix(OCR_RENDER_ZOOM, OCR_RENDER_ZOOM), alpha=False
    )
    image = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(
        pixmap.height, pixmap.width, pixmap.n
    )
    if pixmap.n == 4:
        image = cv2.cvtColor(image, cv2.COLOR_RGBA2RGB)
    return image


def process_pdf(
    path: str | Path,
    *,
    engine: OCREngine | None = None,
    language: str | None = None,
    enhance: bool = True,
) -> list[PageExtraction]:
    """Extract text page by page, choosing direct extraction or OCR per page."""
    engine = engine or OCREngine()

    try:
        document = pymupdf.open(path)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not open PDF: {exc}")

    try:
        if document.needs_pass:
            raise HTTPException(
                status_code=400, detail="Password-protected PDFs are not supported."
            )
        if document.page_count == 0:
            raise HTTPException(status_code=400, detail="This PDF has no pages.")
        if document.page_count > MAX_PAGES:
            raise HTTPException(
                status_code=400,
                detail=f"This PDF has {document.page_count} pages. The limit is {MAX_PAGES}.",
            )

        results: list[PageExtraction] = []
        for index, page in enumerate(document):
            raw_text = page.get_text("text") or ""
            text = raw_text.strip()
            method = "PDF_TEXT"
            confidence = None
            angle = 0.0

            if not has_usable_text(raw_text):
                rendered = _render_page(page)
                preprocessed = preprocess_image(rendered, enhance=enhance)
                angle = preprocessed.angle
                ocr = engine.extract(preprocessed.image, language=language)
                text = ocr.text
                confidence = ocr.confidence
                method = "OCR"

            results.append(
                PageExtraction(
                    page_number=index + 1,
                    method=method,
                    text=text,
                    confidence=confidence,
                    char_count=len(text),
                    angle=angle,
                )
            )
        return results
    finally:
        document.close()