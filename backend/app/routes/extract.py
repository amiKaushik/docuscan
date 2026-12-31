"""POST /api/extract - run the hybrid extraction pipeline on an uploaded document."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services import document_service
from app.services.ocr_service import OCREngine

router = APIRouter(prefix="/api", tags=["extract"])


class ExtractRequest(BaseModel):
    document_id: int
    language: str | None = None
    enhance: bool = True


@router.post("/extract")
def extract(request: ExtractRequest, db: Session = Depends(get_db)):
    """Run text extraction on a previously uploaded document.

    Returns the full document with page-level results (method, confidence,
    deskew angle, character count) so the caller never needs a second request.
    """
    document = document_service.process_document(
        db,
        request.document_id,
        language=request.language,
        enhance=request.enhance,
    )
    return document_service.document_to_dict(document)


@router.get("/languages")
def languages():
    """Tesseract languages installed on this machine."""
    engine = OCREngine()
    return {"available": engine.available(), "languages": engine.languages()}