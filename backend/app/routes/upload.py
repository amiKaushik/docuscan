"""POST /api/upload - accept a file, validate it, store it, return its metadata."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services import document_service
from app.utils.validators import sniff_content, validate_upload

router = APIRouter(prefix="/api", tags=["upload"])


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Store an uploaded document (PDF or image) and return its metadata.

    Validation happens here, not in the extraction step: bad input is rejected
    before anything touches the database or the OCR engine.
    """
    content = await file.read()
    filename = file.filename or "document"
    extension = validate_upload(filename, content)
    sniff_content(content, extension)
    document = document_service.create_document(db, filename, extension, content)
    return document_service.document_to_dict(document)