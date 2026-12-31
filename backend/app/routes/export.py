"""GET /api/export/{id}?format=txt|pdf|docx - download extracted text."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services import document_service, export_service

router = APIRouter(prefix="/api", tags=["export"])

_MEDIA_TYPES = {
    "txt": "text/plain; charset=utf-8",
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@router.get("/export/{document_id}")
def export_document(
    document_id: int,
    format: str = "txt",
    db: Session = Depends(get_db),
):
    """Download the extracted text as TXT, PDF or DOCX."""
    fmt = (format or "txt").lower()
    if fmt not in _MEDIA_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported export format '{fmt}'. Use txt, pdf or docx.",
        )

    document = document_service.get_document(db, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    text = document_service.combined_text(document)
    if not text.strip():
        raise HTTPException(
            status_code=400, detail="There is no extracted text to export."
        )

    title = document.filename
    if fmt == "txt":
        data = export_service.build_txt(text)
    elif fmt == "pdf":
        data = export_service.build_pdf(text, title=title)
    else:
        data = export_service.build_docx(text, title=title)

    filename = f"{Path(document.filename).stem}.{fmt}"
    return Response(
        content=data,
        media_type=_MEDIA_TYPES[fmt],
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )