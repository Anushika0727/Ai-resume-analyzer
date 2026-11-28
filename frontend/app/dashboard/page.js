"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import {
  FileSearch,
  Briefcase,
  Sparkles,
  Route,
  ClipboardCheck,
  CalendarClock,
  Target,
  Loader2,
  ArrowRight,
  ExternalLink,
} from "lucide-react";
import AppShell from "@/components/AppShell";
import EmptyState from "@/components/EmptyState";
import ErrorNotice from "@/components/ErrorNotice";
import { getDashboard } from "@/lib/api";
import { formatDate } from "@/lib/format";

function WidgetCard({ icon: Icon, label, value, sub, href }) {
  const inner = (
    <div className="card flex items-start justify-between gap-3 p-5 transition hover:border-brand-300">
      <div>
        <p className="text-xs font-semibold uppercase tracking-wide text-muted">{label}</p>
        <p className="mt-1.5 font-display text-2xl font-extrabold text-ink">{value}</p>
        {sub && <p className="mt-1 text-xs text-muted">{sub}</p>}
      </div>
      <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-700">
        <Icon size={20} aria-hidden />
      </span>
    </div>
  );
  return href ? <Link href={href}>{inner}</Link> : inner;
}

export default function DashboardPage() {
  const [dash, setDash] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getDashboard()
      .then(setDash)
      .catch((e) => setError(e.message));
  }, []);

  const readinessChart = dash?.readiness?.scores
    ? [
        { name: "Resume Match", score: dash.readiness.scores.resume_match_score, color: "#2563eb" },
        { name: "Eligibility", score: dash.readiness.scores.eligibility_score, color: "#059669" },
        { name: "Prep Readiness", score: dash.readiness.scores.preparation_readiness_score, color: "#0284c7" },
      ]
    : [];

  return (
    <AppShell
      title="Dashboard"
      actions={
        <>
          <Link href="/analyze" className="btn-primary">
            <FileSearch size={16} aria-hidden /> Analyze Resume
          </Link>
          <Link href="/jobs" className="btn-ghost">
            <Briefcase size={16} aria-hidden /> Browse Jobs
          </Link>
        </>
      }
    >
      <div className="mx-auto max-w-6xl space-y-6">
        <ErrorNotice message={error} />

        {!dash && !error ? (
          <p className="flex items-center gap-2 text-muted">
            <Loader2 className="animate-spin" size={18} aria-hidden /> Loading dashboard…
          </p>
        ) : dash ? (
          <>
            {/* 7 Core Dashboard Widgets */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <WidgetCard
                icon={FileSearch}
                label="Resume Score"
                value={dash.has_resume ? `${dash.resume_score.toFixed(0)}%` : "–"}
                sub={dash.has_resume ? "Latest ATS & quality audit" : "Upload resume to score"}
                href="/analyze"
              />
              <WidgetCard
                icon={Briefcase}
                label="Recommended Jobs"
                value={dash.recommended_jobs_count}
                sub={`${dash.high_match_count} high-match opportunities`}
                href="/jobs"
              />
              <WidgetCard
                icon={Target}
                label="High-Match Jobs"
                value={dash.high_match_count}
                sub="65%+ compatibility score"
                href="/jobs?high_match=true"
              />
              <WidgetCard
                icon={Route}
                label="Prep Completion"
                value={`${dash.preparation_completion_pct.toFixed(0)}%`}
                sub={`${dash.active_roadmaps_count} saved roadmap(s)`}
                href="/roadmap"
              />
              <WidgetCard
                icon={Sparkles}
                label="Skills to Improve"
                value={dash.skills_to_improve.length}
                sub={dash.skills_to_improve.slice(0, 2).join(", ") || "No gaps flagged"}
                href="/progress"
              />
              <WidgetCard
                icon={ClipboardCheck}
                label="Applications Submitted"
                value={dash.applications_submitted}
                sub={`${dash.total_applications} total tracked`}
                href="/applications"
              />
              <WidgetCard
                icon={CalendarClock}
                label="Upcoming Interviews"
                value={dash.upcoming_interviews_count}
                sub={dash.upcoming_interviews[0]?.company ? `Next: ${dash.upcoming_interviews[0].company}` : "None scheduled"}
                href="/applications"
              />
              <WidgetCard
                icon={Sparkles}
                label="Profile Completeness"
                value={`${dash.profile_complete_pct}%`}
                sub="Keep skills & projects updated"
                href="/profile"
              />
            </div>

            {!dash.has_resume && dash.recent_analyses.length === 0 && (
              <EmptyState
                icon={FileSearch}
                title="Start with your resume"
                text="Upload your PDF or DOCX resume to extract skills, receive ATS tips, and automatically discover real matching internships and jobs."
                href="/analyze"
                cta="Open Resume Analyzer"
              />
            )}

            <div className="grid gap-6 lg:grid-cols-5">
              {/* 3-Score Readiness Chart */}
              <section className="card p-6 lg:col-span-3">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-lg font-bold text-ink">Job Readiness Overview</h2>
                    <p className="text-xs text-muted">
                      {dash.readiness?.target_job
                        ? `Target: ${dash.readiness.target_job.title} at ${dash.readiness.target_job.company}`
                        : "Baseline profile readiness across Resume Match, Eligibility & Preparation"}
                    </p>
                  </div>
                  <Link href="/progress" className="text-sm font-semibold text-brand-700 hover:underline">
                    Full report
                  </Link>
                </div>
                <div className="mt-4 h-60">
                  <ResponsiveContainer>
                    <BarChart data={readinessChart} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                      <XAxis dataKey="name" tickLine={false} axisLine={false} />
                      <YAxis domain={[0, 100]} tickLine={false} axisLine={false} />
                      <Tooltip formatter={(v) => `${v}%`} />
                      <Bar dataKey="score" radius={[8, 8, 0, 0]}>
                        {readinessChart.map((d) => (
                          <Cell key={d.name} fill={d.color} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <p className="mt-2 text-xs text-muted">
                  Scores measure resume alignment, requirement fit, and task completion—not hiring probability.
                </p>
              </section>

              {/* Skills to Improve + Upcoming Interviews */}
              <section className="card flex flex-col justify-between p-6 lg:col-span-2">
                <div>
                  <h2 className="text-lg font-bold text-ink">Priority Skills to Improve</h2>
                  {dash.skills_to_improve.length > 0 ? (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {dash.skills_to_improve.map((s) => (
                        <span key={s} className="rounded-full bg-miss-bg px-3 py-1 text-xs font-semibold text-miss-fg">
                          {s}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="mt-2 text-sm text-muted">Upload a resume or analyze a target job to surface priority skill gaps.</p>
                  )}

                  <h3 className="mt-6 text-sm font-bold text-ink">Upcoming Interviews</h3>
                  {dash.upcoming_interviews.length > 0 ? (
                    <ul className="mt-2 divide-y divide-line text-sm">
                      {dash.upcoming_interviews.map((app) => (
                        <li key={app.id} className="flex items-center justify-between py-2">
                          <span className="truncate font-medium text-ink">
                            {app.job_role} · <span className="text-muted">{app.company}</span>
                          </span>
                          <span className="shrink-0 text-xs font-semibold text-brand-700">
                            {app.interview_date || "Scheduled"}
                          </span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-2 text-xs text-muted">No upcoming interviews scheduled yet.</p>
                  )}
                </div>
                <Link href="/applications" className="mt-4 inline-flex items-center gap-1 text-sm font-semibold text-brand-700 hover:underline">
                  Manage applications <ArrowRight size={14} aria-hidden />
                </Link>
              </section>
            </div>

            {/* Top Recommended Jobs + Recent Analyses */}
            <div className="grid gap-6 lg:grid-cols-2">
              <section className="card p-6">
                <div className="flex items-center justify-between">
                  <h2 className="text-lg font-bold text-ink">Top Recommended Jobs</h2>
                  <Link href="/jobs" className="text-sm font-semibold text-brand-700 hover:underline">
                    View all
                  </Link>
                </div>
                {dash.top_recommendations.length > 0 ? (
                  <ul className="mt-3 divide-y divide-line">
                    {dash.top_recommendations.map((job) => (
                      <li key={job.job_id} className="flex items-center justify-between gap-3 py-3">
                        <div className="min-w-0">
                          <Link href={`/jobs/${job.job_id}`} className="block truncate font-semibold text-ink hover:text-brand-700">
                            {job.title}
                          </Link>
                          <p className="truncate text-xs text-muted">
                            {job.company} · {job.location} · {job.source}
                          </p>
                        </div>
                        <div className="flex shrink-0 items-center gap-2">
                          <span className="rounded-full bg-brand-50 px-2.5 py-1 text-xs font-bold text-brand-700">
                            {Number(job.compatibility_score).toFixed(0)}%
                          </span>
                          <a
                            href={job.apply_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="rounded-lg border border-line p-1.5 text-muted hover:text-ink"
                            aria-label={`Apply to ${job.title}`}
                          >
                            <ExternalLink size={14} aria-hidden />
                          </a>
                        </div>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-3 text-sm text-muted">
                    No job recommendations loaded yet.{" "}
                    <Link href="/jobs" className="font-semibold text-brand-700 hover:underline">
                      Fetch real jobs now
                    </Link>
                    .
                  </p>
                )}
              </section>

              <section className="card p-6">
                <div className="flex items-center justify-between">
                  <h2 className="text-lg font-bold text-ink">Recent Resume Analyses</h2>
                  <Link href="/history" className="text-sm font-semibold text-brand-700 hover:underline">
                    All history
                  </Link>
                </div>
                {dash.recent_analyses.length > 0 ? (
                  <ul className="mt-3 divide-y divide-line">
                    {dash.recent_analyses.map((a) => (
                      <li key={a.id}>
                        <Link href={`/results?id=${a.id}`} className="flex items-center justify-between gap-3 py-3 hover:text-brand-700">
                          <span className="min-w-0">
                            <span className="block truncate font-semibold">{a.job_title}</span>
                            <span className="text-xs text-muted">
                              {a.company || a.resume_filename} · {formatDate(a.created_at)}
                            </span>
                          </span>
                          <span className="font-display font-bold text-ink">{Number(a.overall_score).toFixed(0)}%</span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-3 text-sm text-muted">No targeted JD comparisons saved yet.</p>
                )}
              </section>
            </div>
          </>
        ) : null}
      </div>
    </AppShell>
  );
}
