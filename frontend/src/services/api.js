import axios from "axios";

/**
 * The API origin comes from VITE_API_URL (see .env.example).
 * Falls back to the local dev server so a fresh clone works with zero config.
 *
 *   local dev  : VITE_API_URL=http://127.0.0.1:8000
 *   deployed   : VITE_API_URL=https://docuscan-api.onrender.com
 */
export const API_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

const api = axios.create({ baseURL: API_URL, timeout: 180000 });

/** Absolute URL for endpoints used directly in <img>, <a> or fetch. */
export const apiUrl = (path) => `${API_URL}${path}`;

export const getHealth = () => api.get("/api/health").then((r) => r.data);

export const getLanguages = () => api.get("/api/languages").then((r) => r.data);

export const listDocuments = () => api.get("/api/documents").then((r) => r.data);

export const getDocument = (id) =>
  api.get(`/api/documents/${id}`).then((r) => r.data);

export const deleteDocument = (id) =>
  api.delete(`/api/documents/${id}`).then((r) => r.data);

export const uploadDocument = (file, onProgress) => {
  const form = new FormData();
  form.append("file", file);
  return api
    .post("/api/upload", form, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (event) => {
        if (onProgress && event.total) {
          onProgress(Math.round((event.loaded / event.total) * 100));
        }
      },
    })
    .then((r) => r.data);
};

export const extractDocument = (documentId, options = {}) =>
  api
    .post("/api/extract", {
      document_id: documentId,
      language: options.language || null,
      enhance: options.enhance !== false,
    })
    .then((r) => r.data);

export const savePages = (id, pages) =>
  api
    .put(`/api/documents/${id}/text`, {
      pages: pages.map((page) => ({
        page_number: page.page_number,
        text: page.text || "",
      })),
    })
    .then((r) => r.data);

export const exportUrl = (id, format) =>
  apiUrl(`/api/export/${id}?format=${format}`);

export const fileUrl = (id) => apiUrl(`/api/documents/${id}/file`);

export const previewUrl = (id, page = 1) =>
  apiUrl(`/api/documents/${id}/preview?page=${page}`);

export function errorMessage(error) {
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((item) => item.msg).join(", ");
  if (error?.code === "ECONNABORTED") return "The server took too long to respond.";
  if (!error?.response) {
    return "Cannot reach the API. If it is the free Render instance, it may be starting up (~1 minute).";
  }
  return error?.message || "Something went wrong.";
}