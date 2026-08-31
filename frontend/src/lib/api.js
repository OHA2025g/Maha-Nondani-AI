import axios from "axios";

// Empty REACT_APP_BACKEND_URL → same-origin `/api` (Easypanel nginx proxy).
const API_BASE = (process.env.REACT_APP_BACKEND_URL || "").replace(/\/$/, "");
const API = `${API_BASE}/api`;

const api = axios.create({ baseURL: API });

api.interceptors.request.use((cfg) => {
  const t = localStorage.getItem("mn_token");
  if (t) cfg.headers.Authorization = `Bearer ${t}`;
  const perspective = localStorage.getItem("mn_perspective");
  if (perspective) cfg.headers["X-Perspective"] = perspective;
  const previewDivision = localStorage.getItem("mn_preview_division");
  if (previewDivision) cfg.headers["X-Division"] = previewDivision;
  const previewDistrict = localStorage.getItem("mn_preview_district");
  if (previewDistrict) cfg.headers["X-District"] = previewDistrict;
  const previewOffice = localStorage.getItem("mn_preview_office");
  if (previewOffice) cfg.headers["X-Office"] = previewOffice;
  return cfg;
});

export const fmtCr = (n) =>
  n == null ? "—" : "₹" + Number(n).toLocaleString("en-IN") + " Cr";
export const fmtNum = (n) =>
  n == null ? "—" : Number(n).toLocaleString("en-IN");
export const fmtPct = (n) => (n == null ? "—" : Number(n).toFixed(1) + "%");

export function downloadExport(path, filename) {
  return api.get(path, { responseType: "blob" }).then((r) => {
    const url = window.URL.createObjectURL(new Blob([r.data]));
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    window.URL.revokeObjectURL(url);
  });
}

export { API };
export default api;
