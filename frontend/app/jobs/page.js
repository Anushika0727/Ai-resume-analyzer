"use client";
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  BookmarkPlus,
  Briefcase,
  CheckCircle2,
  ExternalLink,
  Filter,
  Loader2,
  MapPin,
  RefreshCw,
  Route,
  Search,
} from "lucide-react";
import AppShell from "@/components/AppShell";
import ErrorNotice from "@/components/ErrorNotice";
import EmptyState from "@/components/EmptyState";
import { createApplication, generateRoadmap, getJobRecommendations, searchJobs } from "@/lib/api";
import { formatDate } from "@/lib/format";

function JobsInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [jobs, setJobs] = useState(null);
  const [providerStatus, setProviderStatus] = useState([]);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");
  const [loadingLive, setLoadingLive] = useState(false);
  const [preparingId, setPreparingId] = useState(null);
  const [savingId, setSavingId] = useState(null);

  const [query, setQuery] = useState("");
  const [locationFilter, setLocationFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [highMatch, setHighMatch] = useState(searchParams.get("high_match") === "true");
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [empFilter, setEmpFilter] = useState("all");

  async function loadJobs(refresh = false, overrides = {}) {
    setError("");
    if (refresh) setLoadingLive(true);
    try {
      const res = await getJobRecommendations({
        refresh,
        high_match: overrides.highMatch ?? highMatch,
        remote: overrides.remoteOnly ?? remoteOnly,
        employment_type: overrides.empFilter ?? empFilter,
        location: overrides.locationFilter ?? locationFilter,
        category: overrides.categoryFilter ?? categoryFilter,
        q: overrides.query ?? query,
      });
      setJobs(res.jobs || []);
      if (res.provider_status?.length) setProviderStatus(res.provider_status);
    } catch (e) {
      setError(e.message);
      setJobs([]);
    } finally {
      setLoadingLive(false);
    }
  }

  useEffect(() => {
    loadJobs(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [highMatch, remoteOnly, empFilter]);

  async function handleLiveSearch(e) {
    e.preventDefault();
    setError("");
    setLoadingLive(true);
    try {
      const res = await searchJobs({ query: query.trim(), location: locationFilter.trim() });
      setJobs(res.jobs || []);
      setProviderStatus(res.provider_status || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingLive(false);
    }
  }

  async function handlePrepare(job) {
    setPreparingId(job.job_id);
    setError("");
    try {
      const rm = await generateRoadmap({ job_id: job.job_id });
      router.push(`/roadmap?roadmap_id=${rm.id}`);
    } catch (err) {
      setError(err.message);
      setPreparingId(null);
    }
  }

  async function handleSaveTracker(job) {
    setSavingId(job.job_id);
    setError("");
    setToast("");
    try {
      await createApplication({ job_id: job.job_id, status: "Interested" });
      setToast(`Saved "${job.title}" at ${job.company} to your Application Tracker.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingId(null);
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="card p-5">
        <form onSubmit={handleLiveSearch} className="grid gap-3 md:grid-cols-[1fr_220px_auto_auto]">
          <div className="relative">
            <Search size={16} className="absolute left-3.5 top-3 text-muted" aria-hidden />
            <input
              className="input pl-9"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search role, skill, or company (e.g. Python, React, Intern)"
            />
          </div>
          <div className="relative">
            <MapPin size={16} className="absolute left-3.5 top-3 text-muted" aria-hidden />
            <input
              className="input pl-9"
              value={locationFilter}
              onChange={(e) => setLocationFilter(e.target.value)}
              placeholder="Location (e.g. Remote, India)"
            />
          </div>
          <button type="submit" className="btn-primary" disabled={loadingLive}>
            {loadingLive ? <Loader2 size={16} className="animate-spin" /> : <Search size={16} aria-hidden />} Search Live Jobs
          </button>
          <button
            type="button"
            onClick={() => loadJobs(true)}
            disabled={loadingLive}
            className="btn-ghost"
          >
            <RefreshCw size={16} className={loadingLive ? "animate-spin" : ""} aria-hidden /> Refresh
          </button>
        </form>

        {/* Filters */}
        <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-line pt-4">
          <span className="inline-flex items-center gap-1 text-xs font-semibold uppercase tracking-wide text-muted">
            <Filter size={14} aria-hidden /> Filters:
          </span>
          <button
            type="button"
            onClick={() => setHighMatch((v) => !v)}
            className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
              highMatch ? "bg-brand-600 text-white" : "bg-slate-100 text-ink hover:bg-slate-200"
            }`}
          >
            High-Match (65%+)
          </button>
          <button
            type="button"
            onClick={() => setRemoteOnly((v) => !v)}
            className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
              remoteOnly ? "bg-brand-600 text-white" : "bg-slate-100 text-ink hover:bg-slate-200"
            }`}
          >
            Remote
          </button>
          {[
            { value: "all", label: "All Types" },
            { value: "internship", label: "Internship" },
            { value: "fresher", label: "Fresher" },
            { value: "full_time", label: "Full-time" },
            { value: "part_time", label: "Part-time" },
          ].map((opt) => (
            <button
              key={opt.value}
              type="button"
              onClick={() => setEmpFilter(opt.value)}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                empFilter === opt.value ? "bg-brand-600 text-white" : "bg-slate-100 text-ink hover:bg-slate-200"
              }`}
            >
              {opt.label}
            </button>
          ))}
          <input
            className="input ml-auto w-full sm:w-48 py-1.5 text-xs"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            onBlur={() => loadJobs(false)}
            placeholder="Filter by category…"
          />
        </div>
      </div>

      {providerStatus.length > 0 && (
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
          <span className="font-semibold text-ink">Live Job Sources:</span>
          {providerStatus.map((p) => (
            <span
              key={p.provider}
              className={`rounded-full px-2.5 py-0.5 font-medium ${
                p.status === "ok"
                  ? "bg-match-bg text-match-fg"
                  : p.status === "unconfigured"
                  ? "bg-slate-100 text-muted"
                  : "bg-amber-50 text-amber-800"
              }`}
              title={p.message || p.error || ""}
            >
              {p.provider}: {p.status === "ok" ? `${p.count} real listings` : p.status}
            </span>
          ))}
        </div>
      )}

      <p className="text-xs text-muted">
        All listings come directly from external job providers (never fabricated). Compatibility scores reflect alignment with your resume/profile and are not guaranteed selection probabilities.
      </p>

      <ErrorNotice message={error} />
      {toast && (
        <div className="flex items-center gap-2 rounded-xl bg-match-bg px-4 py-3 text-sm font-medium text-match-fg">
          <CheckCircle2 size={18} aria-hidden /> {toast}
        </div>
      )}

      {jobs === null ? (
        <p className="flex items-center gap-2 text-muted">
          <Loader2 className="animate-spin" size={18} aria-hidden /> Fetching and scoring real job opportunities…
        </p>
      ) : jobs.length === 0 ? (
        <EmptyState
          icon={Briefcase}
          title="No matching jobs found for these filters"
          text="Try clearing filters, searching a broader keyword, or clicking Refresh to fetch live opportunities from configured job providers."
          href="/analyze"
          cta="Analyze or Update Resume"
        />
      ) : (
        <div className="grid gap-5">
          {jobs.map((job) => (
            <article key={job.job_id} className="card p-6">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <Link href={`/jobs/${job.job_id}`} className="font-display text-xl font-bold text-ink hover:text-brand-700">
                      {job.title}
                    </Link>
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold capitalize text-ink">
                      {String(job.employment_type || "full_time").replace("_", " ")}
                    </span>
                    {job.is_remote && (
                      <span className="rounded-full bg-extra-bg px-2.5 py-0.5 text-xs font-semibold text-extra-fg">
                        Remote
                      </span>
                    )}
                    <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-semibold text-brand-700">
                      Source: {job.source}
                    </span>
                  </div>
                  <p className="mt-1 text-sm font-semibold text-muted">
                    {job.company} · {job.location}
                    {job.salary_text ? ` · ${job.salary_text}` : ""}
                  </p>
                  <p className="mt-1 text-xs text-muted">
                    Published: {job.published_at ? formatDate(job.published_at) : "Not provided"}
                    {job.deadline_at ? ` · Deadline: ${formatDate(job.deadline_at)}` : ""}
                    {job.category ? ` · ${job.category}` : ""}
                  </p>
                </div>

                <div className="flex flex-col items-end gap-1 text-right">
                  <span className="rounded-2xl bg-brand-600 px-3.5 py-1.5 font-display text-lg font-extrabold text-white">
                    {Number(job.compatibility_score).toFixed(0)}% Match
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                      job.eligibility_status === "Eligible"
                        ? "bg-match-bg text-match-fg"
                        : "bg-amber-100 text-amber-800"
                    }`}
                  >
                    {job.eligibility_status}
                  </span>
                </div>
              </div>

              <div className="mt-4 grid gap-3 border-t border-line pt-4 sm:grid-cols-3">
                <div>
                  <p className="text-xs font-bold uppercase tracking-wide text-muted">
                    Required Skills ({job.required_skills?.length || 0})
                  </p>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {(job.required_skills || []).slice(0, 6).map((s) => (
                      <span key={s} className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-ink">
                        {s}
                      </span>
                    ))}
                    {!(job.required_skills || []).length && <span className="text-xs text-muted">See full description</span>}
                  </div>
                </div>
                <div>
                  <p className="text-xs font-bold uppercase tracking-wide text-match-fg">
                    Matching Skills ({job.matching_skills?.length || 0})
                  </p>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {(job.matching_skills || []).slice(0, 6).map((s) => (
                      <span key={s} className="rounded-full bg-match-bg px-2.5 py-0.5 text-xs font-semibold text-match-fg">
                        {s}
                      </span>
                    ))}
                    {!(job.matching_skills || []).length && <span className="text-xs text-muted">None matched yet</span>}
                  </div>
                </div>
                <div>
                  <p className="text-xs font-bold uppercase tracking-wide text-miss-fg">
                    Missing Skills ({job.missing_skills?.length || 0})
                  </p>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {(job.missing_skills || []).slice(0, 6).map((s) => (
                      <span key={s} className="rounded-full bg-miss-bg px-2.5 py-0.5 text-xs font-semibold text-miss-fg">
                        {s}
                      </span>
                    ))}
                    {!(job.missing_skills || []).length && <span className="text-xs text-muted">All detected skills covered</span>}
                  </div>
                </div>
              </div>

              <div className="mt-5 flex flex-wrap items-center gap-2.5">
                <a
                  href={job.apply_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn-primary"
                >
                  APPLY NOW <ExternalLink size={15} aria-hidden />
                </a>
                <button
                  type="button"
                  onClick={() => handlePrepare(job)}
                  disabled={preparingId === job.job_id}
                  className="btn border border-brand-200 bg-brand-50 text-brand-700 hover:bg-brand-100"
                >
                  {preparingId === job.job_id ? (
                    <Loader2 size={15} className="animate-spin" />
                  ) : (
                    <Route size={15} aria-hidden />
                  )}
                  PREPARE FOR THIS JOB
                </button>
                <button
                  type="button"
                  onClick={() => handleSaveTracker(job)}
                  disabled={savingId === job.job_id}
                  className="btn-ghost"
                >
                  <BookmarkPlus size={15} aria-hidden /> Save to Tracker
                </button>
                <Link href={`/jobs/${job.job_id}`} className="btn-ghost ml-auto">
                  Full Details & Readiness
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

export default function JobsPage() {
  return (
    <AppShell title="Recommended Jobs">
      <Suspense fallback={null}>
        <JobsInner />
      </Suspense>
    </AppShell>
  );
}
