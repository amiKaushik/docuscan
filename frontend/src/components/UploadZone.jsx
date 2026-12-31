import { useRef, useState } from "react";
import { UploadCloud } from "lucide-react";

const ACCEPT = ".jpg,.jpeg,.png,.pdf";

// Mirror the most restrictive backend limit (8 MB on the free Render instance),
// so the user gets an instant answer instead of waiting for a 413.
const MAX_BYTES = 8 * 1024 * 1024;

function localError(file) {
  const name = file.name.toLowerCase();
  if (!ACCEPT.split(",").some((ext) => name.endsWith(ext))) {
    return `Unsupported file type. Allowed: ${ACCEPT}.`;
  }
  if (file.size > MAX_BYTES) {
    return `That file is ${(file.size / 1024 / 1024).toFixed(1)} MB. The limit is ${MAX_BYTES / 1024 / 1024} MB.`;
  }
  return null;
}

export default function UploadZone({ onFile, busy, progress, onInvalid }) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef(null);

  const handleFiles = (files) => {
    const file = files?.[0];
    if (!file || busy) return;
    const problem = localError(file);
    if (problem) {
      onInvalid?.(problem);
      return;
    }
    onFile(file);
  };

  return (
    <div
      className={`dropzone${dragging ? " dragging" : ""}`}
      onDragOver={(event) => {
        event.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        handleFiles(event.dataTransfer.files);
      }}
      onClick={() => !busy && inputRef.current?.click()}
      role="button"
      tabIndex={0}
    >
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPT}
        hidden
        onChange={(event) => {
          handleFiles(event.target.files);
          event.target.value = "";
        }}
      />
      <UploadCloud size={26} className="dropzone-icon" />
      <p>{busy ? "Uploading…" : "Drag & drop a document"}</p>
      <span>or click to browse · JPG, PNG, PDF · max 8 MB</span>
      {busy && (
        <div className="progress">
          <div style={{ width: `${progress}%` }} />
        </div>
      )}
    </div>
  );
}