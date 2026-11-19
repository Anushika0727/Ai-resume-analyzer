"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Loader2, Trash2 } from "lucide-react";
import AppShell from "@/components/AppShell";
import UploadZone from "@/components/UploadZone";
import ErrorNotice from "@/components/ErrorNotice";
import { analyzeResume } from "@/lib/api";

const MIN_JD = 50;

export default function AnalyzePage() {
  const router = useRouter();
  const [file, setFile] = useState(null);
  const [jobTitle, setJobTitle] = useState("");
  const [company, setCompany] = useState("");
  const [jd, setJd] = useState("");
  const [progress, setProgress] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const jdOk = jd.trim().length >= MIN_JD;
  const ready = file && jobTitle.trim() && jdOk && !loading;

  const missing = [];
  if (!file) missing.push("a resume");
  if (!jobTitle.trim()) missing.push("a job title");
  if (!jdOk) missing.push(`a job description of at least ${MIN_JD} characters`);

  async function submit(e) {
    e.preventDefault();
    if (!ready) return;
    setError(""); setLoading(true); setProgress(0);
    try {
      const analysis = await analyzeResume(
        { file, jobTitle: jobTitle.trim(), company: company.trim(), jobDescription: jd.trim() },
        setProgress
      );
      router.push(`/results?id=${analysis.id}`);
    } catch (err) {
      setError(err.message);
      setLoading(false);
      setProgress(null);
    }
  }

  return (
    <AppShell title="Analyze resume">
      <form onSubmit={submit} className="mx-auto grid max-w-5xl gap-6 lg:grid-cols-2">
        <section className="card p-6">
          <h2 className="text-lg font-bold">1. Your resume</h2>
          <p className="mb-4 mt-1 text-sm text-muted">Scanned image PDFs are not supported yet. Use a file with selectable text.</p>
          <UploadZone
            file={file}
            onSelect={setFile}
            onRemove={() => { setFile(null); setProgress(null); }}
            onError={setError}
            progress={progress}
            disabled={loading}
          />
        </section>

        <section className="card p-6">
          <h2 className="text-lg font-bold">2. The job</h2>
          <div className="mt-4 space-y-4">
            <div>
              <label htmlFor="title" className="mb-1.5 block text-sm font-semibold">Job title</label>
              <input id="title" className="input" value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} placeholder="Frontend Developer" maxLength={120} disabled={loading} />
            </div>
            <div>
              <label htmlFor="company" className="mb-1.5 block text-sm font-semibold">Company <span className="font-normal text-muted">(optional)</span></label>
              <input id="company" className="input" value={company} onChange={(e) => setCompany(e.target.value)} placeholder="Acme Corp" maxLength={120} disabled={loading} />
            </div>
            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <label htmlFor="jd" className="text-sm font-semibold">Job description</label>
                <button type="button" onClick={() => setJd("")} disabled={!jd || loading} className="inline-flex items-center gap-1 text-xs font-semibold text-muted hover:text-ink disabled:opacity-40">
                  <Trash2 size={13} aria-hidden /> Clear
                </button>
              </div>
              <textarea id="jd" className="input min-h-56 resize-y" value={jd} onChange={(e) => setJd(e.target.value)} placeholder="Paste the full job posting here, including responsibilities and required skills." disabled={loading} />
              <p className="mt-1 text-xs text-muted">{jd.length.toLocaleString()} characters</p>
            </div>
          </div>
        </section>

        <div className="space-y-3 lg:col-span-2">
          <ErrorNotice message={error} />
          <div className="flex flex-wrap items-center gap-4">
            <button type="submit" className="btn-primary px-6 py-3" disabled={!ready}>
              {loading ? <><Loader2 className="animate-spin" size={18} aria-hidden /> Analyzing…</> : "Analyze resume"}
            </button>
            {!ready && !loading && <p className="text-sm text-muted">Still needed: {missing.join(", ")}.</p>}
          </div>
        </div>
      </form>
    </AppShell>
  );
}
