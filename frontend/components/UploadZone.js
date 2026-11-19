"use client";
import { useRef, useState } from "react";
import { UploadCloud, FileText, X } from "lucide-react";
import { formatSize } from "@/lib/format";

export const MAX_MB = 5;
const ALLOWED = [".pdf", ".docx"];

export function validateFile(file) {
  const name = file.name.toLowerCase();
  if (!ALLOWED.some((ext) => name.endsWith(ext))) return "Unsupported file type. Upload a PDF or DOCX resume.";
  if (file.size === 0) return "This file is empty. Choose a different resume.";
  if (file.size > MAX_MB * 1024 * 1024) return `File is too large (${formatSize(file.size)}). The limit is ${MAX_MB} MB.`;
  return null;
}

export default function UploadZone({ file, onSelect, onRemove, onError, progress, disabled }) {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);

  const handle = (f) => {
    if (!f) return;
    const err = validateFile(f);
    if (err) { onError(err); return; }
    onError("");
    onSelect(f);
  };

  if (file) {
    return (
      <div className="rounded-2xl border border-line bg-brand-50/60 p-4">
        <div className="flex items-center gap-3">
          <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-white text-brand-600"><FileText size={20} aria-hidden /></span>
          <div className="min-w-0 flex-1">
            <p className="truncate font-semibold">{file.name}</p>
            <p className="text-xs text-muted">{formatSize(file.size)}</p>
          </div>
          <button type="button" onClick={onRemove} disabled={disabled} aria-label="Remove file" className="rounded-lg p-2 text-muted hover:bg-white hover:text-ink disabled:opacity-50">
            <X size={18} />
          </button>
        </div>
        {progress !== null && (
          <div className="mt-3" aria-live="polite">
            <div className="h-2 overflow-hidden rounded-full bg-brand-100">
              <div className="h-full rounded-full bg-brand-600 transition-all" style={{ width: `${progress}%` }} />
            </div>
            <p className="mt-1 text-xs text-muted">{progress < 100 ? `Uploading ${progress}%` : "Upload complete. Analyzing…"}</p>
          </div>
        )}
      </div>
    );
  }

  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => { e.preventDefault(); setDragging(false); handle(e.dataTransfer.files?.[0]); }}
      className={`rounded-2xl border-2 border-dashed px-6 py-10 text-center transition ${dragging ? "border-brand-500 bg-brand-50" : "border-line bg-white"}`}
    >
      <UploadCloud className="mx-auto text-brand-600" size={32} aria-hidden />
      <p className="mt-3 font-semibold">Drag and drop your resume here</p>
      <p className="text-sm text-muted">PDF or DOCX, up to {MAX_MB} MB</p>
      <button type="button" className="btn-ghost mt-4" onClick={() => inputRef.current?.click()}>Browse files</button>
      <input ref={inputRef} type="file" accept=".pdf,.docx" className="sr-only" onChange={(e) => { handle(e.target.files?.[0]); e.target.value = ""; }} />
    </div>
  );
}
