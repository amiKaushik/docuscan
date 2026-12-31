"""Orchestration layer: uploads, extraction runs, history, deletion, previews."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.database.models import Document, Page
from app.services import storage
from app.services.image_service import process_image
from app.services.ocr_service import OCREngine
from app.services.pdf_service import PageExtraction, process_pdf


# --- helpers --------------------------------------------------------------

def _image_to_pages(result) -> list[PageExtraction]:
    """Wrap a single-image result in the same shape as a PDF page list."""
    return [
        PageExtraction(
            page_number=1,
            method=result.method,
            text=result.text,
            confidence=result.confidence,
            char_count=result.char_count,
        )
    ]


def _summarize(pages: Iterable[PageExtraction]) -> str:
    """e.g. 'OCR x1, PDF_TEXT x1' - shown in the UI and stored on the document."""
    counts: dict[str, int] = {}
    for page in pages:
        counts[page.method] = counts.get(page.method, 0) + 1
    return ", ".join(f"{method} x{count}" for method, count in sorted(counts.items()))


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


# --- reads ----------------------------------------------------------------

def get_document(db: Session, document_id: int) -> Document | None:
    return db.get(Document, document_id)


def page_to_dict(page: Page) -> dict:
    return {
        "page_number": page.page_number,
        "method": page.method,
        "text": page.text,
        "confidence": page.confidence,
        "char_count": page.char_count,
        "angle": page.angle,
    }


def combined_text(document: Document, *, include_headers: bool = False) -> str:
    """All page text joined in order - what exports and the API return."""
    parts: list[str] = []
    for page in sorted(document.pages, key=lambda item: item.page_number):
        if include_headers:
            parts.append(f"--- Page {page.page_number} - {page.method} ---\n{page.text}")
        else:
            parts.append(page.text)
    return "\n\n".join(part for part in parts if part and part.strip())


def document_to_dict(document: Document) -> dict:
    pages = [
        page_to_dict(page)
        for page in sorted(document.pages, key=lambda item: item.page_number)
    ]
    return {
        "id": document.id,
        "filename": document.filename,
        "file_type": document.file_type,
        "file_size": document.file_size,
        "page_count": document.page_count,
        "status": document.status,
        "method_summary": document.method_summary,
        "created_at": _iso(document.created_at),
        "updated_at": _iso(document.updated_at),
        "pages": pages,
        "text": combined_text(document),
    }


# --- writes ---------------------------------------------------------------

def create_document(db: Session, filename: str, extension: str, content: bytes) -> Document:
    """Store the bytes through the storage helper and create a `pending` row."""
    stored_name = storage.save_upload(content, extension)
    document = Document(
        filename=filename,
        stored_name=stored_name,
        file_type=extension.lstrip(".").lower(),
        file_size=len(content),
        status="pending",
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def process_document(
    db: Session,
    document_id: int,
    *,
    language: str | None = None,
    enhance: bool = True,
) -> Document:
    """Run the hybrid pipeline and store page-level results."""
    document = get_document(db, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    engine = OCREngine(language=language)

    if document.file_type == "pdf":
        runner = lambda path: process_pdf(  # noqa: E731
            path, engine=engine, language=language, enhance=enhance
        )
    else:
        if not engine.available():
            raise HTTPException(
                status_code=503,
                detail="Tesseract OCR is not available on this server.",
            )
        runner = lambda path: _image_to_pages(  # noqa: E731
            process_image(path, engine=engine, language=language, enhance=enhance)
        )

    document.status = "processing"
    document.method_summary = ""
    db.commit()

    try:
        path = storage.upload_path(document.stored_name)
        if not path.exists():
            raise HTTPException(status_code=404, detail="Stored file is missing.")
        pages = runner(path)
    except HTTPException:
        document.status = "failed"
        db.commit()
        raise
    except Exception as exc:
        document.status = "failed"
        db.commit()
        raise HTTPException(status_code=500, detail=f"Extraction failed: {exc}")

    document.pages.clear()
    for page in pages:
        document.pages.append(
            Page(
                page_number=page.page_number,
                method=page.method,
                text=page.text,
                confidence=page.confidence,
                char_count=page.char_count,
                angle=page.angle,
            )
        )

    document.page_count = len(pages)
    document.method_summary = _summarize(pages)
    document.status = "completed" if any(page.text for page in pages) else "empty"
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def delete_document(db: Session, document_id: int) -> dict:
    """Delete the row (pages cascade) and the stored file."""
    document = get_document(db, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    storage.delete_upload(document.stored_name)
    db.delete(document)
    db.commit()
    return {"deleted": True, "id": document_id}


def render_page_preview(path, page_number: int = 1) -> bytes | None:
    """Render one PDF page to PNG bytes (powers the in-app preview)."""
    import pymupdf

    with pymupdf.open(path) as document:
        if page_number < 1 or page_number > document.page_count:
            return None
        page = document.load_page(page_number - 1)
        pixmap = page.get_pixmap(matrix=pymupdf.Matrix(1.6, 1.6), alpha=False)
        return pixmap.tobytes("png")