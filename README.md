# DocuScan

**Smart document OCR and text extraction.** Upload a scanned image or a PDF, get clean,
editable text back — with TXT, PDF and DOCX export. One page of a PDF may be digital text
and the next a scanned photo; DocuScan decides **per page** and reports which method it used.

- **Live app:** <https://docuscan.onrender.com>
- **Cost:** ₹0 — free tiers only (Render + Neon)
- **Interactive API docs:** Swagger UI is served at `/docs` by the backend — run it locally (below) or use your own deployment

> The backend runs on a free Render instance (0.1 CPU / 512 MB) which **sleeps after 15 minutes
> without traffic**. The first request after a sleep takes up to ~1 minute to wake it; the UI
> shows a "Contacting API…" state instead of failing. Extraction of a 2-page PDF takes ~30 s.

---

## Features

| | |
| --- | --- |
| **Hybrid extraction** | per-page decision between direct PDF text and OCR — never OCRs text that is already digital |
| **Image preprocessing** | deskew, denoise and adaptive threshold before OCR, with the detected angle reported back |
| **Confidence + method per page** | every page carries `method`, `confidence`, `angle` and `char_count` |
| **Editable output** | fix OCR mistakes in the browser, then re-export — edits are stored in the database |
| **Exports** | TXT, PDF (Unicode-capable font), DOCX |
| **History** | documents and results persist in Postgres, so they survive a container restart |
| **Trilingual-ready** | Tesseract language packs are configurable; the local conda install ships 125 languages |
| **Drag & drop UI** | side-by-side original preview and editable text, with client-side type/size validation |

---

## Architecture

```
┌─────────────────────────────┐        ┌──────────────────────────────────────┐
│  Frontend (React 18 + Vite) │        │  Backend (FastAPI, Docker)           │
│  Render Static Site         │        │  Render Web Service, free 0.1 CPU    │
│                             │  HTTPS │                                      │
│  UploadZone  ──axios────────┼───────►│  POST /api/upload    → validate, save│
│  HistoryList ◄──────────────┼────────│  POST /api/extract   → run pipeline  │
│  DocumentView (edit+export) │        │  GET  /api/documents/*               │
└─────────────────────────────┘        │  GET  /api/export/{id}?format=…      │
                                       │                                      │
   VITE_API_URL is baked in at build   │  ┌──────────────────────────────┐    │
   time (no dev proxy, no CORS          │  │ app/services                 │    │
   surprises between environments)      │  │  pdf_service   → per-page    │    │
                                       │  │  image_service → preprocess  │    │
                                       │  │  ocr_service   → tesseract   │    │
                                       │  │  export_service→ txt/pdf/docx│    │
                                       │  │  document_service → DB glue  │    │
                                       │  └──────────────────────────────┘    │
                                       └───────────────┬──────────────────────┘
                                                       │ SQLAlchemy 2
                                       ┌───────────────▼──────────────────────┐
                                       │ Neon Postgres (free) · documents     │
                                       │ + pages (cascade delete)             │
                                       │ local dev falls back to SQLite       │
                                       └──────────────────────────────────────┘
```

### The hybrid extraction engine

For every page of a PDF the pipeline asks one question: **is there already real text here?**

```
extract text layer ──► len(text) >= MIN_TEXT_CHARS (default 30)?
                          │ yes                            │ no
                          ▼                                ▼
                   method = PDF_TEXT                 render page → image
                   (fast, no OCR error)              preprocess (deskew, denoise,
                                                     threshold) → Tesseract OCR
                                                     method = OCR
                                                     + confidence %, deskew angle
```

Results are stored per page, so `method_summary` on the document reads like
`"OCR x1, PDF_TEXT x1"` — that is `mixed.pdf` below, and it is the whole point of the project:
a naive implementation would OCR page 1 as well and lose quality on text that was already perfect.

| Input | Page 1 | Page 2 |
| --- | --- | --- |
| `mixed.pdf` | `PDF_TEXT` — 73 chars, no OCR | `OCR` — **95.6%** confidence, 154 chars |
| `scanned.pdf` | `OCR` 95.8% | `OCR` 95.8% |
| `text.pdf` | `PDF_TEXT` | — |

---

## Tech stack

| Layer | Choice |
| --- | --- |
| API | FastAPI 0.170, Uvicorn, Pydantic 2 |
| OCR | Tesseract 5.5 via `pytesseract` (Docker image installs `tesseract-ocr`) |
| PDF | PyMuPDF (rasterise + text layer) |
| Imaging | OpenCV (headless), Pillow |
| Database | SQLAlchemy 2.1 — SQLite locally, Neon Postgres in production (`psycopg` 3) |
| Exports | ReportLab (PDF), python-docx (DOCX) |
| Frontend | React 18, Vite 6, axios, lucide-react — plain CSS, no UI framework |
| Deploy | Docker on Render (backend), Render Static Site (frontend), Neon Postgres |

---

## Run it locally

### Prerequisites

- Windows 11 with **conda**, or Linux/macOS with conda
- **Tesseract 5** available — `conda install -c conda-forge tesseract -y` gives you 5.5.1 with
  125 language packs
- Node.js 20+ (22 LTS tested) for the frontend

### Backend

```powershell
cd "C:\FROM PHONE\Projects\docuscan"
conda activate docuscan
cd backend
python -m pip install -r requirements.txt
uvicorn main:app --reload
```

Defaults to a local SQLite file (`docuscan.db`) and `backend/uploads/`. Docs at
<http://127.0.0.1:8000/docs>.

The entry point is `backend/main.py` — run uvicorn from the `backend\` directory.

### Frontend

```powershell
cd "C:\FROM PHONE\Projects\docuscan\frontend"
npm install
```

Create `frontend/.env.local` (copy `.env.example`):

```
VITE_API_URL=http://127.0.0.1:8000
```

```powershell
npm run dev
```

<http://localhost:5173>

To point the same frontend at a deployment instead, set `VITE_API_URL` to that backend's base
URL in `frontend/.env.local` and restart `npm run dev`. The base URL is never committed.

---

## API reference

All endpoints are under `/api`. Swagger UI: `/docs`.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | liveness — also the Render health check path |
| `GET` | `/api/languages` | Tesseract languages installed on the server |
| `POST` | `/api/upload` | multipart upload (`file`), returns the document row |
| `POST` | `/api/extract` | `{document_id, language?, enhance?}` → full document with pages |
| `GET` | `/api/documents` | history, newest first |
| `GET` | `/api/documents/{id}` | one document with its pages |
| `GET` | `/api/documents/{id}/file` | the stored original |
| `GET` | `/api/documents/{id}/preview?page=N` | rendered page PNG (used by the UI) |
| `PUT` | `/api/documents/{id}/text` | save edited text, `{pages: [{page_number, text}]}` |
| `GET` | `/api/export/{id}?format=txt\|pdf\|docx` | download the saved text |
| `DELETE` | `/api/documents/{id}` | delete document, pages and stored file |

Limits: `.jpg .jpeg .png .pdf` only, 20 MB local / **8 MB** on the free Render instance,
50 pages local / **8 pages** on Render.

---

## Configuration

Every setting is a `DOCUSCAN_*` environment variable with a local-friendly default.

| Variable | Default | Production | Notes |
| --- | --- | --- | --- |
| `DOCUSCAN_DATABASE_URL` | `sqlite:///./docuscan.db` | Neon `postgresql+psycopg://…?sslmode=require` | `postgres://` is rewritten to `postgresql+psycopg://` automatically |
| `DOCUSCAN_CORS_ORIGINS` | `http://localhost:5173` | `http://localhost:5173,<your frontend origin>` | comma-separated; must contain the exact origin serving the UI |
| `DOCUSCAN_MAX_FILE_SIZE` | `20971520` | `8000000` | bytes |
| `DOCUSCAN_MAX_PAGES` | `50` | `8` | |
| `DOCUSCAN_OCR_RENDER_ZOOM` | `2.0` | `1.5` | PDF page → image scale; lower is faster |
| `DOCUSCAN_TESSERACT_LANG` | `eng` | `eng` | default OCR language |
| `DOCUSCAN_TESSERACT_CMD` | `tesseract` | `/usr/bin/tesseract` (set in the Dockerfile) | |
| `DOCUSCAN_OCR_TIMEOUT_SECONDS` | `120` | | per page |
| `DOCUSCAN_MIN_TEXT_CHARS` | `30` | | page counts as digital text at or above this |
| `DOCUSCAN_UPLOAD_DIR` | `backend/uploads` | `/tmp/docuscan-uploads` | ephemeral in the cloud |
| `DOCUSCAN_DELETE_UPLOAD_AFTER_EXTRACT` | `false` | | |

Frontend: `VITE_API_URL` in `frontend/.env.local` (local) or the static-site environment
(build-time, inlined by Vite).

---

## Deployment

### Backend → Render (Docker)

Render's native Python runtime has no Tesseract and no `apt.txt` hook, so the backend ships as a
Docker image.

- Runtime **Docker**, Root Directory `backend`, Health Check Path `/api/health`
- The image (`python:3.12-slim`) installs `tesseract-ocr`, `tesseract-ocr-eng`, `fonts-dejavu-core`
- `start.sh` prints the Tesseract version and language list at boot, then runs
  `uvicorn main:app --host 0.0.0.0 --port $PORT --workers 1`

### Database → Neon

Neon's free Postgres does not expire after 30 days (Render's own free Postgres is deleted after
30 days, hence Neon). Tables are created by SQLAlchemy `create_all` on first boot.

### Frontend → Render Static Site

Root Directory `frontend`, build `npm ci && npm run build`, publish `dist`, and one build-time
environment variable:

| Key | Value |
| --- | --- |
| `VITE_API_URL` | base URL of your deployed backend, e.g. `https://<your-service>.onrender.com` |

Vite inlines this at build time, so changing it requires a new deploy. It is deliberately not
recorded in this repository.

### Free-tier notes

- 750 instance-hours per workspace per month; a sleeping service consumes none.
- **Don't add a keep-alive pinger** — a service awake 24/7 uses ~744 h on its own.
- The container filesystem is ephemeral: uploads land in `/tmp`. Extracted text, edits and
  document metadata live in Neon, but the *original file* and its preview are gone after a
  redeploy or restart.
- Cold start ~1 minute after 15 idle minutes.

---

## Project layout

```
docuscan/
├── backend/
│   ├── main.py                  FastAPI app + CORS + router wiring
│   ├── requirements.txt
│   ├── Dockerfile · start.sh · .dockerignore
│   ├── app/
│   │   ├── config.py            all DOCUSCAN_* settings
│   │   ├── database/            connection.py, models.py (Document, Page)
│   │   ├── routes/              upload, extract, documents, export
│   │   ├── services/            pdf, image, ocr, export, storage, document
│   │   └── utils/               validators.py, preprocessing.py
│   ├── tests/                   make_samples.py, smoke_ocr.py, test_pipeline.py
│   └── uploads/                 local file storage (gitignored)
└── frontend/
    └── src/
        ├── App.jsx              state + health probe + upload→extract flow
        ├── components/          UploadZone, HistoryList, DocumentView
        └── services/api.js      axios client, VITE_API_URL
```

---

## Testing

```powershell
cd backend
conda activate docuscan

python tests\make_samples.py     # generate 6 sample files in tests\samples
python tests\smoke_ocr.py        # single-image OCR sanity check
python tests\test_pipeline.py    # hybrid pipeline over every sample
```

Measured on the development machine: OCR confidence **94.1–95.8%** on the generated samples,
`154` characters per scanned page, PDF text pages returned verbatim with no OCR pass.

---

## Known limitations

- **No authentication** — every document is visible to anyone with the URL. It is a portfolio
  demo, not a multi-tenant service.
- Cloud Tesseract ships `eng` + `osd` only. Add `tesseract-ocr-ben` / `tesseract-ocr-hin` to the
  Dockerfile's `apt-get install` for Bengali / Hindi.
- Uploaded originals live on the ephemeral filesystem, so previews and downloads of the original
  file disappear on redeploy. Extracted text persists.
- OCR quality depends on the scan. Handwriting is not supported by Tesseract.
- Free Render instance: 0.1 CPU means ~30 s for a 2-page PDF; long documents hit the 8-page cap.
- The deployed frontend necessarily reveals its API base URL: it is compiled into the JS bundle
  and visible in browser network traffic. Keep the URL out of docs, but treat it as public.

---

## Roadmap

- [x] Hybrid per-page extraction (PDF text layer **or** OCR)
- [x] Editable text, TXT/PDF/DOCX export, history in Postgres
- [x] Docker + Neon + free Render deployment, React UI
- [ ] Bengali / Devanagari language packs in the Docker image
- [ ] Object storage (S3/R2) for originals so previews survive redeploys
- [ ] Multi-user accounts and per-user document isolation
- [ ] Batch upload and asynchronous extraction with job progress
