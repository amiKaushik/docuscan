"""DocuScan API entry point.

Run locally from the backend/ directory:
    uvicorn app.main:app --reload
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="DocuScan API",
    description="Smart Document OCR & Text Extraction Platform",
    version="1.0.0",
)

# The React dev server (built in Phase 5) runs on port 5173 and is a different
# origin, so the browser will refuse its calls without these CORS headers.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Welcome to DocuScan API", "status": "running"}


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "project": "DocuScan"}