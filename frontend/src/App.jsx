import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, FileSearch, ScanText } from "lucide-react";
import DocumentView from "./components/DocumentView";
import HistoryList from "./components/HistoryList";
import UploadZone from "./components/UploadZone";
import {
  API_URL,
  deleteDocument,
  errorMessage,
  extractDocument,
  getHealth,
  listDocuments,
  savePages,
  uploadDocument,
} from "./services/api";

export default function App() {
  const [health, setHealth] = useState("checking");
  const [documents, setDocuments] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");

  const activeDoc = documents.find((doc) => doc.id === activeId) || null;

  const refresh = useCallback(async () => {
    const docs = await listDocuments();
    setDocuments(docs);
    return docs;
  }, []);

  useEffect(() => {
    // This first request also wakes a sleeping free Render instance, so a slow
    // answer here is normal: the UI shows "starting up" instead of an error.
    getHealth()
      .then((data) => setHealth(data.status === "healthy" ? "healthy" : "degraded"))
      .catch(() => setHealth("offline"));
    refresh().catch(() => {});
  }, [refresh]);

  const handleFile = async (file) => {
    setError("");
    setUploading(true);
    setProgress(0);
    try {
      const created = await uploadDocument(file, setProgress);
      await refresh();
      setActiveId(created.id);
      // Run extraction straight away so one drop does the whole job.
      setWorking(true);
      const extracted = await extractDocument(created.id, {});
      setDocuments((docs) =>
        docs.map((doc) => (doc.id === extracted.id ? extracted : doc))
      );
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setUploading(false);
      setWorking(false);
    }
  };

  const handleExtract = async (options) => {
    if (!activeDoc) return;
    setError("");
    setWorking(true);
    try {
      const extracted = await extractDocument(activeDoc.id, options);
      setDocuments((docs) =>
        docs.map((doc) => (doc.id === extracted.id ? extracted : doc))
      );
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setWorking(false);
    }
  };

  const handleSaveEdits = async (pages) => {
    if (!activeDoc) return;
    setError("");
    try {
      const saved = await savePages(activeDoc.id, pages);
      setDocuments((docs) =>
        docs.map((doc) => (doc.id === saved.id ? saved : doc))
      );
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const handleDelete = async (id) => {
    setError("");
    setWorking(true);
    try {
      await deleteDocument(id);
      const docs = await refresh();
      setActiveId(docs.length ? docs[0].id : null);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setWorking(false);
    }
  };

  const handlePagesChange = (pages) => {
    setDocuments((docs) =>
      docs.map((doc) =>
        doc.id === activeId
          ? { ...doc, pages, text: pages.map((page) => page.text).join("\n\n") }
          : doc
      )
    );
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">
            <ScanText size={21} />
          </span>
          <div>
            <h1>DocuScan</h1>
            <p>Smart OCR &amp; text extraction</p>
          </div>
        </div>

        <div className={`health${health === "offline" ? " offline" : ""}`}>
          <span className="dot" />
          {health === "checking"
            ? "Contacting API… (first load can take ~1 min)"
            : health === "healthy"
              ? "API healthy"
              : health === "degraded"
                ? "API reachable"
                : "API offline"}
        </div>

        <UploadZone
          onFile={handleFile}
          busy={uploading}
          progress={progress}
          onInvalid={setError}
        />

        {error && (
          <div className="alert">
            <AlertTriangle size={16} style={{ flex: "none", marginTop: 1 }} />
            <span>{error}</span>
          </div>
        )}

        <div className="history">
          <p className="section-label">History</p>
          <HistoryList
            documents={documents}
            activeId={activeId}
            onSelect={setActiveId}
          />
        </div>

        <p className="api-note" title={API_URL}>
          API: {API_URL.replace(/^https?:\/\//, "")}
        </p>
      </aside>

      <main className="workspace">
        {activeDoc ? (
          <DocumentView
            doc={activeDoc}
            working={working}
            onExtract={handleExtract}
            onDelete={handleDelete}
            onPagesChange={handlePagesChange}
            onSaveEdits={handleSaveEdits}
            onReset={() => setActiveId(null)}
          />
        ) : (
          <div className="empty-state">
            <div>
              <FileSearch size={44} style={{ color: "var(--accent)" }} />
              <h2>Upload a document to begin</h2>
              <p>
                Drop a JPG, PNG or PDF on the left. DocuScan detects whether each PDF
                page already contains text, and falls back to OCR with image
                preprocessing when it doesn&apos;t.
              </p>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}