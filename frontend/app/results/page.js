"use client";
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Download, Loader2, CheckCircle2, CircleDashed, FileSearch, Route } from "lucide-react";
import AppShell from "@/components/AppShell";
import ScoreRing from "@/components/ScoreRing";
import SkillTags from "@/components/SkillTags";
import SkillChart from "@/components/SkillChart";
import ErrorNotice from "@/components/ErrorNotice";
import EmptyState from "@/components/EmptyState";
import { downloadPdfReport, generateRoadmap, getAnalysis } from "@/lib/api";
import { scoreLabel, formatDate } from "@/lib/format";

function Results() {
  const router = useRouter();
  const id = useSearchParams().get("id");
  const [a, setA] = useState(null);
  const [error, setError] = useState("");
  const [creatingRoadmap, setCreatingRoadmap] = useState(false);

  useEffect(() => {
    if (!id) return;
    getAnalysis(id).then(setA).catch((e) => setError(e.message));
  }, [id]);

  async function handleGenerateRoadmap() {
    if (!a) return;
    setCreatingRoadmap(true);
    try {
      const rm = await generateRoadmap({ analysis_id: a.id });
      router.push(`/roadmap?roadmap_id=${rm.id}`);
    } catch (e) {
      setError(e.message);
      setCreatingRoadmap(false);
    }
  }

  if (!id) {
    return (
      <EmptyState
        icon={FileSearch}
        title="No report selected"
        text="Run an analysis or open one from your history to see its report."
        href="/analyze"
        cta="Analyze a resume"
      />
    );
  }
  if (error) return <ErrorNotice message={error} />;
  if (!a) {
    return (
      <p className="flex items-center gap-2 text-muted">
        <Loader2 className="animate-spin" size={18} aria-hidden /> Loading report…
      </p>
    );
  }

  const categories = Object.entries(a.skills_by_category || {});
  const important = a.important_missing?.length
    ? a.important_missing
    : (a.roadmap || []).filter((r) => r.priority === "high").map((r) => r.skill);

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <p className="text-sm text-muted">
        {a.job_title}
        {a.company ? ` at ${a.company}` : ""} · {a.resume_filename} · {formatDate(a.created_at)}
      </p>

      <section className="card grid gap-8 p-6 md:grid-cols-[auto_1fr] md:items-center">
        <ScoreRing value={a.overall_score} label="Overall match" />
        <div>
          <h2 className="text-2xl font-bold">{scoreLabel(a.overall_score)}</h2>
          <p className="mt-2 max-w-2xl text-sm text-muted">
            The overall score combines your skill match ({a.skill_match_score.toFixed(0)}%) with how similar your resume wording is to the job description ({a.similarity_score.toFixed(0)}%). It is an indicator of fit, not a probability of selection.
          </p>
        </div>
      </section>

      <section className="grid gap-4 sm:grid-cols-3">
        <div className="card p-5">
          <p className="text-sm text-muted">Text similarity</p>
          <p className="font-display text-3xl font-extrabold">{a.similarity_score.toFixed(1)}%</p>
          <p className="mt-1 text-xs text-muted">TF-IDF and cosine similarity of the two texts.</p>
        </div>
        <div className="card p-5">
          <p className="text-sm text-muted">Skill match</p>
          <p className="font-display text-3xl font-extrabold">{a.skill_match_score.toFixed(1)}%</p>
          <p className="mt-1 text-xs text-muted">Required skills found in your resume.</p>
        </div>
        <div className="card p-5">
          <p className="text-sm text-muted">Missing requirements</p>
          <p className="font-display text-3xl font-extrabold">{a.missing_skills.length}</p>
          <p className="mt-1 text-xs text-muted">Skills the job lists that your resume does not.</p>
        </div>
      </section>

      <section className="card p-6">
        <h2 className="text-lg font-bold">Skill analysis</h2>
        <div className="mt-4 grid gap-6 lg:grid-cols-3">
          <div>
            <h3 className="mb-2 text-sm font-semibold text-match-fg">Matching skills ({a.matching_skills.length})</h3>
            <SkillTags skills={a.matching_skills} tone="match" emptyText="No required skills were found in your resume." />
          </div>
          <div>
            <h3 className="mb-2 text-sm font-semibold text-miss-fg">Missing skills ({a.missing_skills.length})</h3>
            <SkillTags skills={a.missing_skills} tone="missing" emptyText="You cover every skill the job lists." />
          </div>
          <div>
            <h3 className="mb-2 text-sm font-semibold text-extra-fg">Additional skills ({a.additional_skills.length})</h3>
            <SkillTags skills={a.additional_skills} tone="extra" emptyText="No extra skills found." />
          </div>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card p-6">
          <h2 className="text-lg font-bold">Skill distribution</h2>
          <SkillChart matching={a.matching_skills.length} missing={a.missing_skills.length} additional={a.additional_skills.length} />
        </section>
        <section className="card p-6">
          <h2 className="text-lg font-bold">Resume strengths</h2>
          {a.strengths?.length ? (
            <ul className="mt-3 list-disc space-y-2 pl-5 text-sm">
              {a.strengths.map((s) => (
                <li key={s}>{s}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-3 text-sm text-muted">No standout strengths were detected for this role.</p>
          )}
          {categories.length > 0 && (
            <>
              <h3 className="mt-5 text-sm font-semibold">Skills found in your resume by category</h3>
              <dl className="mt-2 space-y-1 text-sm">
                {categories.map(([c, list]) => (
                  <div key={c} className="flex gap-2">
                    <dt className="font-semibold">{c}:</dt>
                    <dd className="text-muted">{list.join(", ")}</dd>
                  </div>
                ))}
              </dl>
            </>
          )}
        </section>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card p-6">
          <h2 className="text-lg font-bold">Improvement & ATS recommendations</h2>
          {a.suggestions?.length ? (
            <ul className="mt-3 list-disc space-y-2 pl-5 text-sm">
              {a.suggestions.map((s) => (
                <li key={s}>{s}</li>
              ))}
            </ul>
          ) : null}
          {a.ats_recommendations?.length > 0 && (
            <>
              <h3 className="mt-4 text-sm font-bold text-brand-700">ATS Check</h3>
              <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-muted">
                {a.ats_recommendations.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </>
          )}
        </section>
        <section className="card p-6">
          <h2 className="text-lg font-bold">Job compatibility</h2>
          <ul className="mt-3 space-y-2 text-sm">
            {(a.experience_indicators || []).map((x) => (
              <li key={x.label} className="flex items-center gap-2">
                {x.found ? (
                  <CheckCircle2 size={16} className="text-match-fg" aria-hidden />
                ) : (
                  <CircleDashed size={16} className="text-muted" aria-hidden />
                )}
                {x.label}
              </li>
            ))}
          </ul>
          {important.length > 0 && (
            <>
              <h3 className="mt-5 text-sm font-semibold">Important missing requirements</h3>
              <div className="mt-2">
                <SkillTags skills={important} tone="missing" />
              </div>
            </>
          )}
        </section>
      </div>

      <div className="flex flex-wrap gap-3">
        <button type="button" onClick={handleGenerateRoadmap} disabled={creatingRoadmap} className="btn-primary">
          {creatingRoadmap ? <Loader2 size={16} className="animate-spin" /> : <Route size={16} aria-hidden />}
          Generate 4–12 Week Prep Roadmap
        </button>
        <button type="button" onClick={() => downloadPdfReport(a.id).catch((e) => setError(e.message))} className="btn-ghost">
          <Download size={16} aria-hidden /> Download PDF report
        </button>
        <Link href="/jobs" className="btn-ghost">View Recommended Jobs</Link>
        <Link href="/analyze" className="btn-ghost">Analyze another resume</Link>
      </div>
    </div>
  );
}

export default function ResultsPage() {
  return (
    <AppShell title="Analysis results">
      <Suspense fallback={null}>
        <Results />
      </Suspense>
    </AppShell>
  );
}
