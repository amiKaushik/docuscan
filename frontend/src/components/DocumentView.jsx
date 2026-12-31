import { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  Download,
  Gauge,
  Loader2,
  RotateCcw,
  Save,
  ScanLine,
  Trash2,
} from "lucide-react";
import { exportUrl, getLanguages, previewUrl } from "../services/api";

const METHODS = {
  PDF_TEXT: { label: "Direct PDF text", className: "badge badge-pdf_text" },
  OCR: { label: "OCR", className: "badge badge-ocr" },
};

function methodBadge(method) {
  const info = METHODS[method] || { label: method, className: "badge" };
  return (
    <span key={method} className={info.className}>
      {info.label}
    </span>
  );
}

export default function DocumentView({
  doc,
  working,
  onExtract,
  onDelete,
  onPagesChange,
  onSaveEdits,
  onReset,
}) {
  const [showControls, setShowControls] = useState(false);
  const [language, setLanguage] = useState("eng");
  const [previewPage, setPreviewPage] = useState(1);
  const [enhance, setEnhance] = useState(true);
  const [languages, setLanguages] = useState([]);

  const [dirty, setDirty] = useState(false);

  // Switching documents must reset the preview pager, otherwise a 2-page PDF
  // leaves "page 2" selected and a 1-page document would request a missing page.
  useEffect(() => {
    setPreviewPage(1);
    setDirty(false);
    setShowControls(false);
  }, [doc.id]);

  const pageCount = doc.page_count || 1;
  const safePage = Math.min(previewPage, pageCount);

  const hasText = doc.pages?.some((page) => page.text?.trim());
  const isPdf = doc.file_type === "pdf";

  const openControls = async () => {
    const next = !showControls;
    setShowControls(next);
    if (next && !languages.length) {
      try {
        const data = await getLanguages();
        setLanguages(data.languages || []);
      } catch {
        setLanguages([]);
      }
    }
  };

  const methods = [...new Set((doc.pages || []).map((page) => page.method))];

  return (
    <div className="card">
      <div className="doc-header">
        <div className="doc-title">
          <h2>{doc.filename}</h2>
          <p>
            {doc.file_type.toUpperCase()} · {(doc.file_size / 1024).toFixed(1)} KB ·{" "}
            {doc.page_count || 1} page{doc.page_count === 1 ? "" : "s"} · status:{" "}
            {doc.status}
          </p>
          <div className="badges">
            {methods.map(methodBadge)}
            {!methods.length && <span className="badge">not extracted yet</span>}
          </div>
        </div>

        <div style={{ display: "flex", gap: 8 }}>
          <button className="btn btn-sm" onClick={openControls}>
            <ChevronDown
              size={15}
              style={{
                transform: showControls ? "rotate(180deg)" : "none",
                transition: "transform .15s ease",
              }}
            />
            Options
          </button>
          <button
            className="btn btn-primary btn-sm"
            disabled={working}
            onClick={() => onExtract({ language, enhance })}
          >
            {working ? (
              <Loader2 size={15} className="spinner" />
            ) : (
              <RotateCcw size={15} />
            )}
            {hasText ? "Re-extract" : "Extract text"}
          </button>
          <button
            className="btn btn-danger btn-sm"
            disabled={working}
            onClick={() => onDelete(doc.id)}
          >
            <Trash2 size={15} />
            Delete
          </button>
        </div>
      </div>

      {showControls && (
        <div className="toolbar">
          <label className="toggle">
            Language
            <select
              value={language}
              onChange={(event) => setLanguage(event.target.value)}
            >
              {(languages.length ? languages : ["eng"]).map((code) => (
                <option key={code} value={code}>
                  {code}
                </option>
              ))}
            </select>
          </label>
          <label className="toggle">
            <input
              type="checkbox"
              checked={enhance}
              onChange={(event) => setEnhance(event.target.checked)}
            />
            Preprocess images (deskew, denoise, threshold)
          </label>
          <span className="spacer" />
          <button className="btn btn-sm" onClick={onReset}>
            New document
          </button>
        </div>
      )}

      {working && (
        <div className="working">
          <Loader2 size={16} className="spinner" />
          Running the hybrid extraction engine…
        </div>
      )}

      <div className="body-split">
        <div className="pane">
          <h3>
            <ScanLine size={14} /> Original
            {isPdf && pageCount > 1 && (
              <span className="pager">
                <button
                  className="btn btn-sm"
                  disabled={safePage <= 1}
                  onClick={() => setPreviewPage(safePage - 1)}
                >
                  Prev
                </button>
                <span>
                  {safePage} / {pageCount}
                </span>
                <button
                  className="btn btn-sm"
                  disabled={safePage >= pageCount}
                  onClick={() => setPreviewPage(safePage + 1)}
                >
                  Next
                </button>
              </span>
            )}
          </h3>
          <img
            className="preview-frame"
            alt={`${doc.filename} preview`}
            src={previewUrl(doc.id, isPdf ? safePage : 1)}
          />
        </div>

        <div className="pane">
          <h3>
            <CheckCircle2 size={14} /> Extracted text (editable)
          </h3>

          {!doc.pages?.length ? (
            <p style={{ color: "var(--muted)", fontSize: 13.5 }}>
              Nothing extracted yet. Click <strong>Extract text</strong> to run
              OCR / PDF text extraction on this document.
            </p>
          ) : (
            <div className="text-pages">
              {doc.pages.map((page, index) => (
                <div className="page-block" key={page.page_number}>
                  <div className="page-block-head">
                    <span>Page {page.page_number}</span>
                    {methodBadge(page.method)}
                    {page.confidence != null && (
                      <span className="badge">
                        <Gauge size={12} /> {page.confidence}% confidence
                      </span>
                    )}
                    {Math.abs(page.angle || 0) > 0.15 && (
                      <span className="badge badge-warn">
                        deskewed {page.angle.toFixed(1)}°
                      </span>
                    )}
                    <span className="badge">{page.char_count} chars</span>
                    {!page.text?.trim() && (
                      <span className="badge badge-warn">
                        <AlertTriangle size={12} /> no text found
                      </span>
                    )}
                  </div>
                  <textarea
                    value={page.text || ""}
                    spellCheck={false}
                    placeholder="No text detected on this page."
                    onChange={(event) => {
                      setDirty(true);
                      onPagesChange(
                        doc.pages.map((item, pageIndex) =>
                          pageIndex === index
                            ? {
                                ...item,
                                text: event.target.value,
                                char_count: event.target.value.length,
                              }
                            : item
                        )
                      );
                    }}
                  />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {hasText && (
        <div
          className="toolbar"
          style={{
            borderBottom: "none",
            borderTop: "1px solid var(--border)",
          }}
        >
          <span className="section-label" style={{ margin: 0 }}>
            Export
          </span>
          {["txt", "pdf", "docx"].map((format) => (
            <a
              key={format}
              className="btn btn-sm"
              href={exportUrl(doc.id, format)}
              style={{ textDecoration: "none" }}
            >
              <Download size={14} /> {format.toUpperCase()}
            </a>
          ))}
          <button
            className="btn btn-primary btn-sm"
            disabled={!dirty || working}
            onClick={async () => {
              await onSaveEdits(doc.pages);
              setDirty(false);
            }}
          >
            <Save size={14} /> {dirty ? "Save edits" : "Saved"}
          </button>
          <span className="spacer" />
          <span style={{ fontSize: 12.5, color: "var(--muted)" }}>
            Exports use the saved text.
          </span>
        </div>
      )}
    </div>
  );
}