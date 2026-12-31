import { FileImage, FileText } from "lucide-react";

function when(iso) {
  if (!iso) return "";
  const date = new Date(`${iso}Z`.replace("ZZ", "Z"));
  const parsed = Number.isNaN(date.getTime()) ? new Date(iso) : date;
  return parsed.toLocaleString(undefined, {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function HistoryList({ documents, activeId, onSelect }) {
  if (!documents.length) {
    return (
      <p className="empty-history">
        No documents yet. Upload one to get started.
      </p>
    );
  }

  return (
    <div className="history-list">
      {documents.map((doc) => (
        <button
          key={doc.id}
          className={`history-item${doc.id === activeId ? " active" : ""}`}
          onClick={() => onSelect(doc.id)}
        >
          <span className="icon">
            {doc.file_type === "pdf" ? (
              <FileText size={16} />
            ) : (
              <FileImage size={16} />
            )}
          </span>
          <span style={{ minWidth: 0 }}>
            <span className="history-name">{doc.filename}</span>
            <span className="history-meta">
              {doc.status} · {doc.page_count || 1} page
              {doc.page_count === 1 ? "" : "s"} · {when(doc.created_at)}
            </span>
          </span>
        </button>
      ))}
    </div>
  );
}