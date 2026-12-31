"""Document history, edits, previews and deletion."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import Document
from app.services import document_service, storage

router = APIRouter(prefix="/api", tags=["documents"])

_MEDIA_TYPES = {
    "pdf": "application/pdf",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
}


class PageEdit(BaseModel):
    page_number: int
    text: str


class PagesUpdate(BaseModel):
    pages: list[PageEdit]


@router.get("/documents")
def list_documents(limit: int = 50, db: Session = Depends(get_db)):
    """History, newest first."""
    documents = (
        db.execute(select(Document).order_by(Document.created_at.desc()).limit(limit))
        .scalars()
        .all()
    )
    return [document_service.document_to_dict(document) for document in documents]


@router.get("/documents/{document_id}")
def get_document(document_id: int, db: Session = Depends(get_db)):
    document = document_service.get_document(db, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return document_service.document_to_dict(document)


@router.get("/documents/{document_id}/file")
def get_original_file(document_id: int, db: Session = Depends(get_db)):
    """Stream the original upload (PDF or image)."""
    document = document_service.get_document(db, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    path = storage.upload_path(document.stored_name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Stored file is missing")

    media_type = _MEDIA_TYPES.get(document.file_type, "application/octet-stream")
    return FileResponse(path, media_type=media_type, filename=document.filename)


@router.get("/documents/{document_id}/preview")
def get_preview(document_id: int, page: int = 1, db: Session = Depends(get_db)):
    """Render a page as PNG so PDFs can be previewed in a browser."""
    document = document_service.get_document(db, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    path = storage.upload_path(document.stored_name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Stored file is missing")

    if document.file_type != "pdf":
        media_type = _MEDIA_TYPES.get(document.file_type, "image/png")
        return FileResponse(path, media_type=media_type)

    preview = document_service.render_page_preview(path, page)
    if preview is None:
        raise HTTPException(status_code=404, detail=f"Page {page} does not exist.")
    return Response(content=preview, media_type="image/png")


@router.put("/documents/{document_id}/text")
def update_text(
    document_id: int,
    payload: PagesUpdate,
    db: Session = Depends(get_db),
):
    """Persist user edits so exports use the corrected text."""
    document = document_service.get_document(db, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    by_number = {page.page_number: page for page in document.pages}
    updated = 0
    for edit in payload.pages:
        page = by_number.get(edit.page_number)
        if page is None:
            continue
        page.text = edit.text
        page.char_count = len(edit.text)
        updated += 1

    if updated:
        document.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(document)
    return document_service.document_to_dict(document)


@router.delete("/documents/{document_id}")
def delete_document(document_id: int, db: Session = Depends(get_db)):
    return document_service.delete_document(db, document_id)