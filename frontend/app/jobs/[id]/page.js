"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { ArrowLeft, BookmarkPlus, CheckCircle2, ExternalLink, Loader2, Route } from "lucide-react";
import AppShell from "@/components/AppShell";
import ScoreRing from "@/components/ScoreRing";
import SkillTags from "@/components/SkillTags";
import ErrorNotice from "@/components/ErrorNotice";
import { createApplication, generateRoadmap, getJobDetail } from "@/lib/api";
import { formatDate } from "@/lib/format";

export default function JobDetailPage() {
  const { id } = useParams();
  const router = useRouter();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");
  const [weeks, setWeeks] = useState("");
  const [preparing, setPreparing] = useState(false);

  useEffect(() => {
    if (!id) return;
    getJobDetail(id).then(setData).catch((e) => setError(e.message));
  }, [id]);

  async function handlePrepare() {
    setPreparing(true);
    setError("");
    try {
      const payload = { job_id: id };
      if (weeks) payload.duration_weeks = Number(weeks);
      const rm = await generateRoadmap(payload);
      router.push(`/roadmap?roadmap_id=${rm.id}`);
    } catch (e) {
      setError(e.message);
      setPreparing(false);
    }
  }

  async function handleSave() {
    setError("");
    try {
      await createApplication({ job_id: id, status: "Interested" });
      setToast("Job saved to your Application Tracker.");
    } catch (e) {
      setError(e.message);
    }
  }

  const job = data?.job;
  const readiness = data?.readiness;

  return (
    <AppShell
      title="Job Details"
      actions={
        <Link href="/jobs" className="btn-ghost">
          <ArrowLeft size={16} aria-hidden /> Back to Jobs
        </Link>
      }
    >
      <div className="mx-auto max-w-6xl space-y-6">
        <ErrorNotice message={error} />
        {toast && (
          <div className="flex items-center gap-2 rounded-xl bg-match-bg px-4 py-3 text-sm font-medium text-match-fg">
            <CheckCircle2 size={18} /> {toast}
          </div>
        )}

        {!job && !error ? (
          <p className="flex items-center gap-2 text-muted">
            <Loader2 className="animate-spin" size={18} /> Loading job details…
          </p>
        ) : job ? (
          <>
            <section className="card p-6">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <h2 className="text-2xl font-extrabold text-ink">{job.title}</h2>
                  <p className="mt-1 text-base font-semibold text-muted">
                    {job.company} · {job.location}
                  </p>
                  <p className="mt-1 text-xs text-muted">
                    Source: {job.source} · Type: {String(job.employment_type || "").replace("_", " ")} ·
                    {job.salary_text ? ` Salary: ${job.salary_text} ·` : ""} Published:{" "}
                    {job.published_at ? formatDate(job.published_at) : "Not provided"}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <a href={job.apply_url} target="_blank" rel="noopener noreferrer" className="btn-primary">
                    APPLY NOW <ExternalLink size={16} />
                  </a>
                  <button type="button" onClick={handleSave} className="btn-ghost">
                    <BookmarkPlus size={16} /> Save to Tracker
                  </button>
                </div>
              </div>

              <div className="mt-5 flex flex-wrap items-center gap-3 rounded-xl bg-brand-50 p-4">
                <label className="text-sm font-semibold text-ink">Roadmap duration:</label>
                <select
                  className="input w-44 py-1.5"
                  value={weeks}
                  onChange={(e) => setWeeks(e.target.value)}
                >
                  <option value="">Auto (based on gaps)</option>
                  <option value="4">4 weeks</option>
                  <option value="8">8 weeks</option>
                  <option value="12">12 weeks</option>
                </select>
                <button type="button" onClick={handlePrepare} disabled={preparing} className="btn-primary">
                  {preparing ? <Loader2 size={16} className="animate-spin" /> : <Route size={16} />}
                  PREPARE FOR THIS JOB
                </button>
              </div>
            </section>

            {/* 3 Separate Readiness Scores */}
            {readiness?.scores && (
              <section className="card p-6">
                <h3 className="text-lg font-bold text-ink">Job Readiness Assessment</h3>
                <p className="mt-1 text-xs text-muted">{readiness.disclaimer}</p>
                <div className="mt-5 grid gap-6 sm:grid-cols-3">
                  <div className="flex flex-col items-center rounded-2xl border border-line p-4 text-center">
                    <ScoreRing value={readiness.scores.resume_match_score} size={130} label="Resume Match" />
                    <p className="mt-2 text-xs text-muted">Similarity between your resume and job requirements</p>
                  </div>
                  <div className="flex flex-col items-center rounded-2xl border border-line p-4 text-center">
                    <ScoreRing value={readiness.scores.eligibility_score} size={130} label="Eligibility" />
                    <p className="mt-2 text-xs font-semibold text-ink">{readiness.scores.eligibility_status}</p>
                  </div>
                  <div className="flex flex-col items-center rounded-2xl border border-line p-4 text-center">
                    <ScoreRing value={readiness.scores.preparation_readiness_score} size={130} label="Prep Readiness" />
                    <p className="mt-2 text-xs text-muted">Based on completed roadmap tasks & practical skills</p>
                  </div>
                </div>
              </section>
            )}

            {/* Compatibility Breakdown + Skills */}
            <div className="grid gap-6 lg:grid-cols-2">
              <section className="card p-6 space-y-4">
                <h3 className="text-lg font-bold">Compatibility Breakdown ({Number(job.compatibility_score).toFixed(0)}%)</h3>
                <dl className="space-y-2 text-sm">
                  <div className="flex justify-between"><dt className="text-muted">Skills Similarity</dt><dd className="font-bold">{job.skills_similarity}%</dd></div>
                  <div className="flex justify-between"><dt className="text-muted">Education Compatibility</dt><dd className="font-bold">{job.education_compatibility}%</dd></div>
                  <div className="flex justify-between"><dt className="text-muted">Experience Compatibility</dt><dd className="font-bold">{job.experience_compatibility}%</dd></div>
                  <div className="flex justify-between"><dt className="text-muted">Project Relevance</dt><dd className="font-bold">{job.project_relevance}%</dd></div>
                  <div className="flex justify-between"><dt className="text-muted">Eligibility Score</dt><dd className="font-bold">{job.eligibility_score}% ({job.eligibility_status})</dd></div>
                </dl>
              </section>

              <section className="card p-6 space-y-4">
                <h3 className="text-lg font-bold">Skills Comparison</h3>
                <div>
                  <p className="mb-1.5 text-xs font-bold uppercase text-match-fg">Matching Skills</p>
                  <SkillTags skills={job.matching_skills || []} tone="match" emptyText="No matching skills detected yet." />
                </div>
                <div>
                  <p className="mb-1.5 text-xs font-bold uppercase text-miss-fg">Missing Skills</p>
                  <SkillTags skills={job.missing_skills || []} tone="missing" emptyText="No missing skills detected." />
                </div>
              </section>
            </div>

            <section className="card p-6">
              <h3 className="text-lg font-bold">Full Job Description</h3>
              <p className="mt-3 whitespace-pre-line text-sm leading-relaxed text-ink">{job.description}</p>
            </section>
          </>
        ) : null}
      </div>
    </AppShell>
  );
}
