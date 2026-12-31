"""ORM models: one Document row, many Page rows."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database.connection import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    stored_name = Column(String(255), nullable=False, unique=True)
    file_type = Column(String(16), nullable=False)  # pdf | png | jpg | jpeg
    file_size = Column(Integer, default=0)

    status = Column(String(16), default="pending", index=True)  # pending|completed|empty|failed
    page_count = Column(Integer, default=0)
    method_summary = Column(String(120), default="")  # e.g. "OCR x1, PDF_TEXT x1"

    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    pages = relationship(
        "Page",
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="Page.page_number",
    )


class Page(Base):
    __tablename__ = "pages"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(
        Integer,
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    page_number = Column(Integer, nullable=False)
    method = Column(String(16), default="OCR")  # PDF_TEXT | OCR
    text = Column(Text, default="")
    confidence = Column(Float, nullable=True)  # 0-100, null for PDF_TEXT
    char_count = Column(Integer, default=0)
    angle = Column(Float, default=0.0)  # deskew angle applied

    document = relationship("Document", back_populates="pages")