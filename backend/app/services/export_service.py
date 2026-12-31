"""Build downloadable files from extracted text: TXT, PDF, DOCX."""
from __future__ import annotations

import io
from pathlib import Path

from docx import Document as DocxDocument
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

# Fonts able to render non-Latin text (Bengali, Hindi, ...) in the PDF export.
_UNICODE_FONT_CANDIDATES = [
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
]


def _unicode_font() -> str:
    """Register and return a Unicode-capable font, or fall back to Helvetica."""
    for candidate in _UNICODE_FONT_CANDIDATES:
        if Path(candidate).exists():
            try:
                pdfmetrics.registerFont(TTFont("DocuScanUnicode", candidate))
                return "DocuScanUnicode"
            except Exception:
                continue
    return "Helvetica"


def build_txt(text: str) -> bytes:
    return text.encode("utf-8")


def build_pdf(text: str, title: str = "DocuScan Export") -> bytes:
    buffer = io.BytesIO()
    font = _unicode_font()
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("DocuScanTitle", parent=styles["Title"], fontName=font)
    body_style = ParagraphStyle(
        "DocuScanBody", parent=styles["BodyText"], fontName=font, fontSize=10, leading=15
    )

    story = [Paragraph(title, title_style), Spacer(1, 6 * mm)]
    for line in text.split("\n"):
        escaped = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        story.append(Paragraph(escaped if escaped.strip() else "&nbsp;", body_style))

    document = SimpleDocTemplate(buffer, pagesize=A4, title=title)
    document.build(story)
    return buffer.getvalue()


def build_docx(text: str, title: str = "DocuScan Export") -> bytes:
    buffer = io.BytesIO()
    document = DocxDocument()
    document.add_heading(title, level=1)
    for line in text.split("\n"):
        document.add_paragraph(line)
    document.save(buffer)
    return buffer.getvalue()