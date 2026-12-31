"""DocuScan API entry point.

Run locally from the backend/ directory:
    uvicorn app.main:app --reload
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import CORS_ORIGINS
from app.database.connection import Base, engine
from app.database import models  # noqa: F401  (registers the models with Base)
from app.routes import documents, export, extract, upload

app = FastAPI(
    title="DocuScan API",
    description="Smart Document OCR & Text Extraction Platform",
    version="1.0.0",
)

# The React dev server (built in Phase 5) runs on port 5173 and is a different
# origin, so the browser will refuse its calls without these CORS headers.
# Origins come from DOCUSCAN_CORS_ORIGINS (comma separated) so the same code
# works for the Vite dev server and the deployed frontend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Create the tables on startup. Idempotent: only missing tables are created.
Base.metadata.create_all(bind=engine)


# Every route module exposes `router`; wiring them here keeps main.py readable.
for api_router in (upload.router, extract.router, documents.router, export.router):
    app.include_router(api_router)

@app.get("/")
def home():
    return {"message": "Welcome to DocuScan API", "status": "running"}


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "project": "DocuScan"}