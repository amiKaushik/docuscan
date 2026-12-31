#!/usr/bin/env sh
# Container entry point.
# Render provides $PORT; docker-compose or `docker run` may not.
set -e

PORT="${PORT:-8000}"

# Fail loudly at boot if the OCR engine is missing, instead of returning 500s later.
if command -v tesseract >/dev/null 2>&1; then
    echo "[docuscan] tesseract $(tesseract --version 2>&1 | head -n1)"
    echo "[docuscan] languages: $(tesseract --list-langs 2>&1 | tail -n +2 | tr '\n' ' ')"
else
    echo "[docuscan] WARNING: tesseract binary not found in this image" >&2
fi

# 0.0.0.0 (not 127.0.0.1) so the platform proxy can reach the app.
# One worker: the free instance has 0.1 CPU, and OCR is CPU-bound anyway.
exec uvicorn main:app --host 0.0.0.0 --port "$PORT" --workers 1