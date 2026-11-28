"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AlertCircle, CheckCircle2, Loader2, TrendingUp } from "lucide-react";
import AppShell from "@/components/AppShell";
import ScoreRing from "@/components/ScoreRing";
import SkillTags from "@/components/SkillTags";
import ErrorNotice from "@/components/ErrorNotice";
import { getReadiness, listRoadmaps } from "@/lib/api";

export default function ProgressPage() {
  const [roadmaps, setRoadmaps] = useState([]);
  const [selectedRoadmapId, setSelectedRoadmapId] = useState("");
  const [assessment, setAssessment] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    listRoadmaps()
      .then((rms) => {
        setRoadmaps(rms);
        if (rms.length) setSelectedRoadmapId(rms[0].id);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    getReadiness(selectedRoadmapId ? { roadmap_id: selectedRoadmapId } : {})
      .then(setAssessment)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [selectedRoadmapId]);

  const activeRoadmap = roadmaps.find((r) => r.id === selectedRoadmapId) || roadmaps[0];
  const weeklyChart = (activeRoadmap?.progress?.weeks || []).map((w) => ({
    week: `W${w.week_number}`,
    completion: w.percentage,
  }));

  return (
    <AppShell title="My Progress & Readiness">
      <div className="mx-auto max-w-6xl space-y-6">
        {roadmaps.length > 0 && (
          <div className="flex flex-wrap items-center justify-between gap-3">
            <label className="text-sm font-semibold text-ink">
              Assess readiness for roadmap:
              <select
                className="input ml-3 inline-block w-auto"
                value={selectedRoadmapId}
                onChange={(e) => setSelectedRoadmapId(e.target.value)}
              >
                {roadmaps.map((rm) => (
                  <option key={rm.id} value={rm.id}>
                    {rm.job_title} {rm.company ? `(${rm.company})` : ""}
                  </option>
                ))}
              </select>
            </label>
            <Link href="/roadmap" className="btn-ghost">Open Roadmap Tasks</Link>
          </div>
        )}

        <ErrorNotice message={error} />

        {loading || !assessment ? (
          <p className="flex items-center gap-2 text-muted">
            <Loader2 className="animate-spin" size={18} /> Calculating readiness assessment…
          </p>
        ) : (
          <>
            <section className="card p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-xl font-bold text-ink">{assessment.overall_assessment}</h2>
                  {assessment.target_job && (
                    <p className="text-sm text-muted">
                      Target role: {assessment.target_job.title} at {assessment.target_job.company}
                    </p>
                  )}
                </div>
                <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700">
                  <TrendingUp size={14} aria-hidden /> 3-Axis Assessment
                </span>
              </div>
              <p className="mt-2 text-xs text-muted">{assessment.disclaimer}</p>

              <div className="mt-6 grid gap-6 sm:grid-cols-3">
                <div className="flex flex-col items-center rounded-2xl border border-line p-5 text-center">
                  <ScoreRing value={assessment.scores.resume_match_score} size={140} label="Resume Match" />
                  <h3 className="mt-3 font-bold text-ink">A. Resume Match Score</h3>
                  <p className="mt-1 text-xs text-muted">Measures similarity between your resume and job requirements.</p>
                </div>
                <div className="flex flex-col items-center rounded-2xl border border-line p-5 text-center">
                  <ScoreRing value={assessment.scores.eligibility_score} size={140} label="Eligibility" />
                  <h3 className="mt-3 font-bold text-ink">B. Eligibility Score</h3>
                  <p className="mt-1 text-xs text-muted">
                    Status: <strong className="text-ink">{assessment.scores.eligibility_status}</strong>
                  </p>
                </div>
                <div className="flex flex-col items-center rounded-2xl border border-line p-5 text-center">
                  <ScoreRing value={assessment.scores.preparation_readiness_score} size={140} label="Prep Readiness" />
                  <h3 className="mt-3 font-bold text-ink">C. Preparation Readiness</h3>
                  <p className="mt-1 text-xs text-muted">Measures completed learning tasks, assessments, and practical skills.</p>
                </div>
              </div>
            </section>

            <div className="grid gap-6 lg:grid-cols-2">
              <section className="card p-6">
                <h3 className="flex items-center gap-2 text-lg font-bold text-match-fg">
                  <CheckCircle2 size={18} aria-hidden /> Strengths
                </h3>
                <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-ink">
                  {assessment.strengths.map((s) => (
                    <li key={s}>{s}</li>
                  ))}
                </ul>

                <h3 className="mt-6 flex items-center gap-2 text-lg font-bold text-miss-fg">
                  <AlertCircle size={18} aria-hidden /> Weaknesses & Gaps
                </h3>
                <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-ink">
                  {assessment.weaknesses.map((w) => (
                    <li key={w}>{w}</li>
                  ))}
                </ul>
              </section>

              <section className="card space-y-5 p-6">
                <div>
                  <h3 className="text-lg font-bold text-ink">Skills Requiring Improvement</h3>
                  <div className="mt-3">
                    <SkillTags
                      skills={assessment.skills_requiring_improvement || []}
                      tone="missing"
                      emptyText="No missing skills flagged for this target."
                    />
                  </div>
                </div>
                <div>
                  <h3 className="text-lg font-bold text-ink">Recommended Next Steps</h3>
                  <ul className="mt-2 list-disc space-y-2 pl-5 text-sm text-muted">
                    {assessment.recommended_next_steps.map((step) => (
                      <li key={step}>{step}</li>
                    ))}
                  </ul>
                </div>
              </section>
            </div>

            {weeklyChart.length > 0 && (
              <section className="card p-6">
                <h3 className="text-lg font-bold text-ink">Weekly Preparation Completion</h3>
                <div className="mt-4 h-64">
                  <ResponsiveContainer>
                    <BarChart data={weeklyChart} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                      <XAxis dataKey="week" tickLine={false} axisLine={false} />
                      <YAxis domain={[0, 100]} tickLine={false} axisLine={false} />
                      <Tooltip formatter={(v) => `${v}%`} />
                      <Bar dataKey="completion" name="Completion %" fill="#2563eb" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </section>
            )}
          </>
        )}
      </div>
    </AppShell>
  );
}
