"""Where uploaded files live.

Every read/write of an uploaded document goes through this module. Today that is the
local filesystem (DOCUSCAN_UPLOAD_DIR). To move to object storage later (Cloudflare R2,
S3, Supabase) only this file changes - the rest of the app keeps calling
save_upload/upload_path/delete_upload.
"""
from __future__ import annotations

import uuid
from pathlib import Path

from app.config import UPLOAD_DIR


def save_upload(content: bytes, extension: str) -> str:
    """Write bytes to disk under a random name and return that name.

    The random name means two users uploading `invoice.pdf` can never collide, and
    the original filename is never used as a filesystem path (no path-traversal risk).
    """
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{extension}"
    (UPLOAD_DIR / stored_name).write_bytes(content)
    return stored_name


def upload_path(stored_name: str) -> Path:
    """Absolute path of a stored upload."""
    return UPLOAD_DIR / stored_name


def upload_exists(stored_name: str) -> bool:
    return upload_path(stored_name).exists()


def delete_upload(stored_name: str) -> bool:
    """Remove a stored upload. Returns False if it was already gone."""
    try:
        upload_path(stored_name).unlink()
        return True
    except FileNotFoundError:
        return False