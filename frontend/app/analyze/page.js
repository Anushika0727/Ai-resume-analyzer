"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Briefcase,
  CheckCircle2,
  ExternalLink,
  FileText,
  History,
  Loader2,
  Sparkles,
  Trash2,
} from "lucide-react";
import AppShell from "@/components/AppShell";
import UploadZone from "@/components/UploadZone";
import ErrorNotice from "@/components/ErrorNotice";
import ScoreRing from "@/components/ScoreRing";
import SkillTags from "@/components/SkillTags";
import { analyzeResume, analyzeStandaloneResume, deleteResume, listResumes } from "@/lib/api";
import { formatDate } from "@/lib/format";

export default function AnalyzePage() {
  const router = useRouter();
  const [mode, setMode] = useState("audit"); // "audit" | "compare"
  const [file, setFile] = useState(null);
  const [targetRole, setTargetRole] = useState("");
  const [company, setCompany] = useState("");
  const [jd, setJd] = useState("");
  const [progress, setProgress] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [auditResult, setAuditResult] = useState(null);
  const [savedResumes, setSavedResumes] = useState([]);

  useEffect(() => {
    listResumes().then(setSavedResumes).catch(() => {});
  }, []);

  const jdOk = jd.trim().length >= 50;
  const ready = mode === "audit" ? Boolean(file && !loading) : Boolean(file && targetRole.trim() && jdOk && !loading);

  async function submit(e) {
    e.preventDefault();
    if (!ready) return;
    setError("");
    setLoading(true);
    setProgress(0);
    try {
      if (mode === "compare") {
        const analysis = await analyzeResume(
          { file, jobTitle: targetRole.trim(), company: company.trim(), jobDescription: jd.trim() },
          setProgress
        );
        router.push(`/results?id=${analysis.id}`);
        return;
      }

      const res = await analyzeStandaloneResume(
        {
          file,
          targetRole: targetRole.trim(),
          company: company.trim(),
          jobDescription: jd.trim().length >= 30 ? jd.trim() : "",
        },
        setProgress
      );
      setAuditResult(res);
      setSavedResumes((prev) => [res.resume, ...prev.filter((r) => r.id !== res.resume.id)]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setProgress(null);
    }
  }

  async function removeSavedResume(id) {
    try {
      await deleteResume(id);
      setSavedResumes((prev) => prev.filter((r) => r.id !== id));
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <AppShell
      title="Resume Analyzer"
      actions={
        <Link href="/history" className="btn-ghost">
          <History size={16} aria-hidden /> Analysis History
        </Link>
      }
    >
      <div className="mx-auto max-w-6xl space-y-8">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setMode("audit")}
            className={mode === "audit" ? "btn-primary" : "btn-ghost"}
          >
            <Sparkles size={16} aria-hidden /> Full Resume Audit & Smart Job Match
          </button>
          <button
            type="button"
            onClick={() => setMode("compare")}
            className={mode === "compare" ? "btn-primary" : "btn-ghost"}
          >
            <FileText size={16} aria-hidden /> Compare Against Job Description
          </button>
        </div>

        <form onSubmit={submit} className="grid gap-6 lg:grid-cols-2">
          <section className="card p-6">
            <h2 className="text-lg font-bold">1. Upload Resume (PDF or DOCX)</h2>
            <p className="mb-4 mt-1 text-sm text-muted">
              Extracts contact info, education, skills, projects, experience, internships, certifications, and ATS suggestions.
            </p>
            <UploadZone
              file={file}
              onSelect={setFile}
              onRemove={() => {
                setFile(null);
                setProgress(null);
              }}
              onError={setError}
              progress={progress}
              disabled={loading}
            />
          </section>

          <section className="card p-6">
            <h2 className="text-lg font-bold">
              {mode === "audit" ? "2. Target Role (Optional)" : "2. Target Job Description"}
            </h2>
            <div className="mt-4 space-y-4">
              <div>
                <label htmlFor="title" className="mb-1.5 block text-sm font-semibold">
                  {mode === "audit" ? "Preferred / Target Role" : "Job Title"}
                </label>
                <input
                  id="title"
                  className="input"
                  value={targetRole}
                  onChange={(e) => setTargetRole(e.target.value)}
                  placeholder="e.g., Backend Developer, Software Engineer Intern"
                  maxLength={120}
                  disabled={loading}
                />
              </div>

              {mode === "compare" && (
                <div>
                  <label htmlFor="company" className="mb-1.5 block text-sm font-semibold">
                    Company <span className="font-normal text-muted">(optional)</span>
                  </label>
                  <input
                    id="company"
                    className="input"
                    value={company}
                    onChange={(e) => setCompany(e.target.value)}
                    placeholder="Acme Corp"
                    maxLength={120}
                    disabled={loading}
                  />
                </div>
              )}

              <div>
                <div className="mb-1.5 flex items-center justify-between">
                  <label htmlFor="jd" className="text-sm font-semibold">
                    Job Description {mode === "audit" && <span className="font-normal text-muted">(optional)</span>}
                  </label>
                  <button
                    type="button"
                    onClick={() => setJd("")}
                    disabled={!jd || loading}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-muted hover:text-ink disabled:opacity-40"
                  >
                    <Trash2 size={13} aria-hidden /> Clear
                  </button>
                </div>
                <textarea
                  id="jd"
                  className="input min-h-40 resize-y"
                  value={jd}
                  onChange={(e) => setJd(e.target.value)}
                  placeholder={
                    mode === "audit"
                      ? "Optionally paste a job description, or leave blank to audit your resume and auto-match live jobs."
                      : "Paste the full job posting here (minimum 50 characters)."
                  }
                  disabled={loading}
                />
                {mode === "compare" && <p className="mt-1 text-xs text-muted">{jd.length} characters (min 50)</p>}
              </div>
            </div>
          </section>

          <div className="space-y-3 lg:col-span-2">
            <ErrorNotice message={error} />
            <button type="submit" className="btn-primary px-6 py-3" disabled={!ready}>
              {loading ? (
                <>
                  <Loader2 className="animate-spin" size={18} aria-hidden /> Analyzing & Matching Jobs…
                </>
              ) : mode === "audit" ? (
                "Analyze Resume & Discover Matching Jobs"
              ) : (
                "Compare Resume & Job Description"
              )}
            </button>
          </div>
        </form>

        {auditResult?.resume && (
          <div className="space-y-6">
            <section className="card grid gap-6 p-6 md:grid-cols-[auto_1fr] md:items-center">
              <ScoreRing value={auditResult.resume.resume_score} label="Resume Score" />
              <div className="space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="text-2xl font-bold text-ink">
                    {auditResult.resume.extracted_name || auditResult.resume.filename}
                  </h2>
                  {auditResult.analysis?.id && (
                    <Link href={`/results?id=${auditResult.analysis.id}`} className="btn-ghost">
                      View JD Comparison Report
                    </Link>
                  )}
                </div>
                <p className="text-sm text-muted">
                  {[
                    auditResult.resume.extracted_email,
                    auditResult.resume.extracted_phone,
                    `${auditResult.resume.word_count} words`,
                  ]
                    .filter(Boolean)
                    .join(" · ")}
                </p>
                <div className="pt-2">
                  <Link href="/jobs" className="btn-primary">
                    <Briefcase size={16} aria-hidden /> View {auditResult.recommended_jobs_count || ""} Matched Jobs
                  </Link>
                </div>
              </div>
            </section>

            <div className="grid gap-6 lg:grid-cols-2">
              <section className="card p-6">
                <h3 className="text-lg font-bold">Extracted Skills ({auditResult.resume.extracted_skills.length})</h3>
                <div className="mt-3">
                  <SkillTags skills={auditResult.resume.extracted_skills} tone="match" emptyText="No taxonomy skills detected." />
                </div>
                <h4 className="mt-5 text-sm font-bold text-miss-fg">
                  Missing Target Skills ({auditResult.resume.missing_skills.length})
                </h4>
                <div className="mt-2">
                  <SkillTags skills={auditResult.resume.missing_skills} tone="missing" emptyText="All baseline target skills covered!" />
                </div>
              </section>

              <section className="card p-6 space-y-4">
                <div>
                  <h3 className="text-lg font-bold">Strong Points</h3>
                  <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-ink">
                    {auditResult.resume.strong_points.map((s) => (
                      <li key={s}>{s}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h3 className="text-lg font-bold">Improvement Suggestions</h3>
                  <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-muted">
                    {auditResult.resume.improvement_suggestions.map((s) => (
                      <li key={s}>{s}</li>
                    ))}
                  </ul>
                </div>
              </section>
            </div>

            <section className="card p-6">
              <h3 className="text-lg font-bold">ATS Recommendations</h3>
              <ul className="mt-3 grid gap-2 sm:grid-cols-2">
                {auditResult.resume.ats_recommendations.map((rec) => (
                  <li key={rec} className="flex items-start gap-2 rounded-xl bg-brand-50/70 p-3 text-sm text-ink">
                    <CheckCircle2 size={16} className="mt-0.5 shrink-0 text-brand-700" aria-hidden />
                    <span>{rec}</span>
                  </li>
                ))}
              </ul>
            </section>

            <section className="card grid gap-6 p-6 md:grid-cols-2">
              <div>
                <h3 className="font-bold">Education</h3>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted">
                  {(auditResult.resume.extracted_education || []).length
                    ? auditResult.resume.extracted_education.map((x, i) => <li key={i}>{x}</li>)
                    : <li>No explicit education lines extracted.</li>}
                </ul>
                <h3 className="mt-4 font-bold">Certifications</h3>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted">
                  {(auditResult.resume.extracted_certifications || []).length
                    ? auditResult.resume.extracted_certifications.map((x, i) => <li key={i}>{x}</li>)
                    : <li>None extracted.</li>}
                </ul>
              </div>
              <div>
                <h3 className="font-bold">Projects</h3>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted">
                  {(auditResult.resume.extracted_projects || []).length
                    ? auditResult.resume.extracted_projects.slice(0, 5).map((x, i) => <li key={i}>{x}</li>)
                    : <li>None extracted.</li>}
                </ul>
                <h3 className="mt-4 font-bold">Work Experience & Internships</h3>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted">
                  {[...(auditResult.resume.extracted_experience || []), ...(auditResult.resume.extracted_internships || [])]
                    .slice(0, 5)
                    .map((x, i) => <li key={i}>{x}</li>)}
                  {!(auditResult.resume.extracted_experience?.length || auditResult.resume.extracted_internships?.length) && (
                    <li>None extracted.</li>
                  )}
                </ul>
              </div>
            </section>

            {auditResult.recommended_jobs_preview?.length > 0 && (
              <section className="card p-6">
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-bold">Automatically Matched Live Jobs</h3>
                  <Link href="/jobs" className="text-sm font-semibold text-brand-700 hover:underline">
                    See all matches
                  </Link>
                </div>
                <div className="mt-4 grid gap-4 md:grid-cols-2">
                  {auditResult.recommended_jobs_preview.slice(0, 4).map((job) => (
                    <div key={job.job_id} className="rounded-xl border border-line p-4">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <Link href={`/jobs/${job.job_id}`} className="font-bold text-ink hover:text-brand-700">
                            {job.title}
                          </Link>
                          <p className="text-xs text-muted">{job.company} · {job.location} · {job.source}</p>
                        </div>
                        <span className="rounded-full bg-brand-50 px-2.5 py-1 text-xs font-bold text-brand-700">
                          {Number(job.compatibility_score).toFixed(0)}% Match
                        </span>
                      </div>
                      <div className="mt-3 flex flex-wrap gap-2">
                        <a href={job.apply_url} target="_blank" rel="noopener noreferrer" className="btn-primary py-1.5 text-xs">
                          APPLY NOW <ExternalLink size={12} aria-hidden />
                        </a>
                        <Link href={`/jobs/${job.job_id}`} className="btn-ghost py-1.5 text-xs">
                          Details & Prepare
                        </Link>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </div>
        )}

        {savedResumes.length > 0 && (
          <section className="card p-6">
            <h2 className="text-lg font-bold">Saved Resume History</h2>
            <div className="mt-3 divide-y divide-line">
              {savedResumes.map((r) => (
                <div key={r.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                  <div>
                    <p className="font-semibold text-ink">{r.filename}</p>
                    <p className="text-xs text-muted">
                      Score: {Number(r.resume_score).toFixed(0)}% · {r.extracted_skills?.length || 0} skills · {formatDate(r.created_at)}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setAuditResult({ resume: r, recommended_jobs_preview: [] })}
                      className="btn-ghost py-1.5 text-xs"
                    >
                      Inspect
                    </button>
                    <button
                      type="button"
                      onClick={() => removeSavedResume(r.id)}
                      className="btn-ghost py-1.5 text-xs text-miss-fg"
                      aria-label={`Delete ${r.filename}`}
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}
      </div>
    </AppShell>
  );
}
