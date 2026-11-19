export const formatDate = (iso) =>
  iso ? new Date(iso).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" }) : "";

export const formatSize = (bytes) =>
  bytes < 1024 * 1024 ? `${(bytes / 1024).toFixed(0)} KB` : `${(bytes / (1024 * 1024)).toFixed(1)} MB`;

export const scoreLabel = (s) =>
  s >= 75 ? "Strong match" : s >= 50 ? "Partial match" : s >= 25 ? "Weak match" : "Low match";
