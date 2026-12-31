"""Upload validation: extension, size and magic bytes.

Limits come from app.config so they can be tightened in the cloud
(DOCUSCAN_MAX_FILE_SIZE / DOCUSCAN_MAX_PAGES) without touching code.
"""
from __future__ import annotations

import io
import os

from fastapi import HTTPException
from PIL import Image

from app.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE


def validate_upload(filename: str, content: bytes) -> str:
    """Validate an uploaded file and return its lowercase extension."""
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext or '(none)'}'. Allowed: {allowed}",
        )
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=(
                f"File is too large ({len(content) / (1024 * 1024):.1f} MB). "
                f"Maximum allowed size is {MAX_FILE_SIZE // (1024 * 1024)} MB."
            ),
        )
    return ext


def sniff_content(content: bytes, ext: str) -> None:
    """Verify the bytes actually look like the claimed file type.

    A renamed .exe must not be accepted just because it ends in .pdf.
    """
    if ext == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise HTTPException(status_code=400, detail="This file is not a valid PDF.")
        return

    try:
        with Image.open(io.BytesIO(content)) as image:
            image.verify()
    except Exception:
        raise HTTPException(
            status_code=400, detail="This file is not a valid PNG/JPEG image."
        )