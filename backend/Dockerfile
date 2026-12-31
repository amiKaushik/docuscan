# DocuScan API - production image for Render's free tier (Docker runtime).
#
# Render's *native* Python runtime cannot install tesseract-ocr, so the backend
# is deployed as a Docker service instead. See docs/02-deployment-constraints.md.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# --- System packages ---------------------------------------------------------
# tesseract-ocr      : the OCR engine (pytesseract shells out to this binary)
# tesseract-ocr-eng  : English traineddata. Add tesseract-ocr-ben / -hin if you
#                      want Bengali/Hindi - each adds ~15 MB to the image.
# fonts-dejavu-core  : Unicode font so the PDF export can render non-Latin text
RUN apt-get update && apt-get install -y --no-install-recommends \
        tesseract-ocr \
        tesseract-ocr-eng \
        fonts-dejavu-core \
        curl \
    && rm -rf /var/lib/apt/lists/*

# --- Python dependencies -----------------------------------------------------
# Copied first so Docker caches this layer: editing app code does not reinstall.
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

# --- Application -------------------------------------------------------------
COPY . .

# 20 MB default is too generous for a 512 MB instance - overridden per environment.
ENV DOCUSCAN_MAX_FILE_SIZE=8000000 \
    DOCUSCAN_MAX_PAGES=8 \
    DOCUSCAN_OCR_RENDER_ZOOM=1.5 \
    DOCUSCAN_UPLOAD_DIR=/tmp/docuscan-uploads \
    DOCUSCAN_TESSERACT_CMD=tesseract

# Render injects $PORT; start.sh falls back to 8000 for plain `docker run`.
RUN chmod +x start.sh
EXPOSE 8000

CMD ["./start.sh"]