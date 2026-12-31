"""Central configuration for DocuScan.

Every setting comes from an environment variable prefixed with DOCUSCAN_, with
sensible local defaults. Nothing is hardcoded, so the same code runs locally
(SQLite + disk) and on Render (Neon Postgres + ephemeral disk).
"""
from __future__ import annotations

import os
from pathlib import Path

try:  # python-dotenv is optional at runtime
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

BACKEND_DIR = Path(__file__).resolve().parent.parent

if load_dotenv is not None:
    load_dotenv(BACKEND_DIR / ".env")


def _env(name: str, default: str) -> str:
    return os.getenv(f"DOCUSCAN_{name}", default)


def _env_int(name: str, default: int) -> int:
    try:
        return int(_env(name, str(default)))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(_env(name, str(default)))
    except ValueError:
        return default


def _env_bool(name: str, default: bool) -> bool:
    return _env(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


# --- Database -------------------------------------------------------------
# Local:   sqlite:///./docuscan.db
# Render:  postgresql+psycopg://user:pass@host/db?sslmode=require
DATABASE_URL = _env("DATABASE_URL", "sqlite:///./docuscan.db")

# --- File storage ---------------------------------------------------------
UPLOAD_DIR = Path(_env("UPLOAD_DIR", str(BACKEND_DIR / "uploads")))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# --- Upload guards --------------------------------------------------------
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}
MAX_FILE_SIZE = _env_int("MAX_FILE_SIZE", 20 * 1024 * 1024)  # 20 MB local, 8 MB on Render
MAX_PAGES = _env_int("MAX_PAGES", 50)

# --- OCR ------------------------------------------------------------------
TESSERACT_CMD = _env("TESSERACT_CMD", "tesseract")
TESSERACT_LANG = _env("TESSERACT_LANG", "eng")
OCR_TIMEOUT_SECONDS = _env_int("OCR_TIMEOUT_SECONDS", 120)  # per page
OCR_RENDER_ZOOM = _env_float("OCR_RENDER_ZOOM", 2.0)  # PDF page -> image scale
MIN_TEXT_CHARS = _env_int("MIN_TEXT_CHARS", 30)  # page counts as text if >= this

# --- Behaviour ------------------------------------------------------------
DELETE_UPLOAD_AFTER_EXTRACT = _env_bool("DELETE_UPLOAD_AFTER_EXTRACT", False)
CORS_ORIGINS = [
    origin.strip()
    for origin in _env("CORS_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]