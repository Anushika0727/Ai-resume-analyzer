"use client";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  BookOpen,
  CheckCircle2,
  Circle,
  Loader2,
  PlayCircle,
  Plus,
  RefreshCw,
  Route as RouteIcon,
  Trash2,
} from "lucide-react";
import AppShell from "@/components/AppShell";
import ErrorNotice from "@/components/ErrorNotice";
import EmptyState from "@/components/EmptyState";
import SkillTags from "@/components/SkillTags";
import {
  deleteRoadmap,
  generateRoadmap,
  listRoadmaps,
  regenerateRoadmap,
  toggleRoadmapTask,
} from "@/lib/api";

const PRIORITY_BADGE = {
  high: "bg-miss-bg text-miss-fg",
  medium: "bg-amber-100 text-amber-800",
  low: "bg-extra-bg text-extra-fg",
};

const TASK_TYPE_LABEL = {
  study: "Study",
  practice: "Practice Exercise",
  assignment: "Assignment",
  mini_project: "Mini-Project",
  weekly_test: "Weekly Test",
  interview_tech: "Technical Interview",
  interview_hr: "HR Interview",
  aptitude: "Aptitude",
  application_prep: "Final Application",
};

function RoadmapInner() {
  const params = useSearchParams();
  const initialRoadmapId = params.get("roadmap_id");

  const [roadmaps, setRoadmaps] = useState(null);
  const [activeId, setActiveId] = useState(initialRoadmapId || "");
  const [selectedWeek, setSelectedWeek] = useState(1);
  const [regenWeeks, setRegenWeeks] = useState("4");
  const [busyTask, setBusyTask] = useState("");
  const [busyRegen, setBusyRegen] = useState(false);
  const [showCreate, setShowCreate] = useState(false);
  const [customTitle, setCustomTitle] = useState("");
  const [customJd, setCustomJd] = useState("");
  const [customWeeks, setCustomWeeks] = useState("4");
  const [error, setError] = useState("");

  useEffect(() => {
    listRoadmaps()
      .then((list) => {
        setRoadmaps(list);
        if (list.length) {
          const match = initialRoadmapId && list.find((r) => r.id === initialRoadmapId);
          const chosen = match || list[0];
          setActiveId(chosen.id);
          setRegenWeeks(String(chosen.duration_weeks || 4));
          const nxt = chosen.progress?.next_incomplete_task;
          if (nxt) setSelectedWeek(nxt.week_number);
        }
      })
      .catch((e) => {
        setError(e.message);
        setRoadmaps([]);
      });
  }, [initialRoadmapId]);

  const active = roadmaps?.find((r) => r.id === activeId) || roadmaps?.[0] || null;

  function selectRoadmap(id) {
    setActiveId(id);
    const found = roadmaps?.find((r) => r.id === id);
    if (found) {
      setRegenWeeks(String(found.duration_weeks || 4));
      setSelectedWeek(found.progress?.next_incomplete_task?.week_number || 1);
    }
  }

  async function handleToggle(task) {
    if (!active) return;
    setBusyTask(task.id);
    setError("");
    try {
      const updated = await toggleRoadmapTask(active.id, task.id, !task.is_completed);
      setRoadmaps((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusyTask("");
    }
  }

  async function handleRegenerate() {
    if (!active) return;
    setBusyRegen(true);
    setError("");
    try {
      const updated = await regenerateRoadmap(active.id, Number(regenWeeks));
      setRoadmaps((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
      setSelectedWeek(1);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusyRegen(false);
    }
  }

  async function handleDelete(id) {
    if (!window.confirm("Delete this preparation roadmap?")) return;
    try {
      await deleteRoadmap(id);
      const next = roadmaps.filter((r) => r.id !== id);
      setRoadmaps(next);
      if (next.length) selectRoadmap(next[0].id);
    } catch (e) {
      setError(e.message);
    }
  }

  async function handleCreateCustom(e) {
    e.preventDefault();
    if (!customTitle.trim()) return;
    setError("");
    setBusyRegen(true);
    try {
      const created = await generateRoadmap({
        job_title: customTitle.trim(),
        job_description: customJd.trim() || customTitle.trim(),
        duration_weeks: Number(customWeeks),
      });
      setRoadmaps((prev) => [created, ...(prev || [])]);
      setActiveId(created.id);
      setSelectedWeek(1);
      setShowCreate(false);
      setCustomTitle("");
      setCustomJd("");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyRegen(false);
    }
  }

  if (roadmaps === null) {
    return (
      <p className="flex items-center gap-2 text-muted">
        <Loader2 className="animate-spin" size={18} /> Loading preparation roadmaps…
      </p>
    );
  }

  const weekTasks = active ? (active.tasks || []).filter((t) => t.week_number === selectedWeek) : [];
  const weekSummary = active?.progress?.weeks?.find((w) => w.week_number === selectedWeek);
  const nextTask = active?.progress?.next_incomplete_task;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {roadmaps.length > 0 && (
            <select
              aria-label="Select saved roadmap"
              className="input w-auto min-w-[260px]"
              value={active?.id || ""}
              onChange={(e) => selectRoadmap(e.target.value)}
            >
              {roadmaps.map((rm) => (
                <option key={rm.id} value={rm.id}>
                  {rm.job_title} {rm.company ? `(${rm.company})` : ""} · {rm.duration_weeks}w ({rm.progress?.percentage || 0}%)
                </option>
              ))}
            </select>
          )}
        </div>
        <button type="button" onClick={() => setShowCreate((s) => !s)} className="btn-primary">
          <Plus size={16} aria-hidden /> New Custom Roadmap
        </button>
      </div>

      <ErrorNotice message={error} />

      {showCreate && (
        <form onSubmit={handleCreateCustom} className="card space-y-4 p-6">
          <h2 className="text-lg font-bold">Generate Personalized Roadmap for Any Role</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-sm font-semibold">Target Job Role</label>
              <input
                className="input"
                required
                value={customTitle}
                onChange={(e) => setCustomTitle(e.target.value)}
                placeholder="e.g., Full Stack Developer"
              />
            </div>
            <div>
              <label className="mb-1 block text-sm font-semibold">Duration</label>
              <select className="input" value={customWeeks} onChange={(e) => setCustomWeeks(e.target.value)}>
                <option value="4">4 weeks (Intensive)</option>
                <option value="8">8 weeks (Balanced)</option>
                <option value="12">12 weeks (Comprehensive)</option>
              </select>
            </div>
          </div>
          <div>
            <label className="mb-1 block text-sm font-semibold">Job Description / Required Skills</label>
            <textarea
              className="input min-h-24"
              value={customJd}
              onChange={(e) => setCustomJd(e.target.value)}
              placeholder="Paste required skills or job description…"
            />
          </div>
          <div className="flex gap-2">
            <button type="submit" className="btn-primary" disabled={busyRegen}>
              {busyRegen ? <Loader2 size={16} className="animate-spin" /> : "Generate Plan"}
            </button>
            <button type="button" onClick={() => setShowCreate(false)} className="btn-ghost">
              Cancel
            </button>
          </div>
        </form>
      )}

      {!active ? (
        <EmptyState
          icon={RouteIcon}
          title="No preparation roadmap yet"
          text="Open Recommended Jobs and click 'PREPARE FOR THIS JOB', or create a custom roadmap above."
          href="/jobs"
          cta="Browse Recommended Jobs"
        />
      ) : (
        <>
          {/* Header & Controls */}
          <section className="card p-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <h2 className="text-2xl font-bold text-ink">
                  {active.job_title}
                  {active.company ? ` · ${active.company}` : ""}
                </h2>
                <p className="mt-1 text-sm text-muted">
                  {active.duration_weeks}-week structured plan · {active.progress?.completed_tasks || 0} of{" "}
                  {active.progress?.total_tasks || 0} tasks completed ({active.progress?.percentage || 0}%)
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <select
                  aria-label="Regenerate duration"
                  className="input w-auto py-2 text-xs"
                  value={regenWeeks}
                  onChange={(e) => setRegenWeeks(e.target.value)}
                >
                  <option value="4">4 weeks</option>
                  <option value="8">8 weeks</option>
                  <option value="12">12 weeks</option>
                </select>
                <button type="button" onClick={handleRegenerate} disabled={busyRegen} className="btn-ghost">
                  <RefreshCw size={15} className={busyRegen ? "animate-spin" : ""} aria-hidden /> Regenerate
                </button>
                <button
                  type="button"
                  onClick={() => handleDelete(active.id)}
                  className="btn-ghost text-miss-fg"
                  aria-label="Delete roadmap"
                >
                  <Trash2 size={15} />
                </button>
              </div>
            </div>

            <div className="mt-4 h-3 overflow-hidden rounded-full bg-slate-100">
              <div
                className="h-full rounded-full bg-brand-600 transition-all"
                style={{ width: `${active.progress?.percentage || 0}%` }}
              />
            </div>

            {nextTask && (
              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-brand-50 px-4 py-3 text-sm">
                <div className="flex items-center gap-2 text-brand-900">
                  <PlayCircle size={18} className="shrink-0 text-brand-700" aria-hidden />
                  <span>
                    <strong>Next up (Week {nextTask.week_number}, Day {nextTask.day_number}):</strong> {nextTask.title}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => setSelectedWeek(nextTask.week_number)}
                  className="text-xs font-bold text-brand-700 hover:underline"
                >
                  Jump to Week {nextTask.week_number}
                </button>
              </div>
            )}
          </section>

          {/* Skills Overview */}
          <div className="grid gap-6 lg:grid-cols-2">
            <section className="card p-5">
              <h3 className="text-sm font-bold uppercase tracking-wide text-match-fg">
                Skills You Already Possess ({active.possessed_skills?.length || 0})
              </h3>
              <div className="mt-3">
                <SkillTags skills={active.possessed_skills || []} tone="match" emptyText="None matched directly yet." />
              </div>
            </section>
            <section className="card p-5">
              <h3 className="text-sm font-bold uppercase tracking-wide text-miss-fg">
                Missing Skills & Priorities ({active.skill_priorities?.length || 0})
              </h3>
              {active.skill_priorities?.length ? (
                <div className="mt-3 flex flex-wrap gap-2">
                  {active.skill_priorities.map((sp) => (
                    <span
                      key={sp.skill}
                      className={`rounded-full px-3 py-1 text-xs font-semibold ${PRIORITY_BADGE[sp.priority] || PRIORITY_BADGE.medium}`}
                    >
                      {sp.skill} · {sp.priority.toUpperCase()}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="mt-2 text-sm text-muted">No missing skills flagged; plan focuses on mastery & interview prep.</p>
              )}
            </section>
          </div>

          {/* Weekly Progress Tabs + Tasks */}
          <section className="card p-6">
            <h3 className="text-lg font-bold text-ink">Weekly Schedule & Task Tracking</h3>
            <div className="mt-4 flex flex-wrap gap-2">
              {(active.progress?.weeks || []).map((w) => (
                <button
                  key={w.week_number}
                  type="button"
                  onClick={() => setSelectedWeek(w.week_number)}
                  className={`rounded-xl px-3.5 py-2 text-xs font-bold transition ${
                    selectedWeek === w.week_number
                      ? "bg-brand-600 text-white"
                      : "border border-line bg-white text-ink hover:bg-slate-50"
                  }`}
                >
                  Week {w.week_number} ({w.completed}/{w.total})
                </button>
              ))}
            </div>

            {weekSummary && (
              <div className="mt-4 rounded-xl border border-line bg-slate-50 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-semibold text-ink">{weekSummary.objective}</p>
                  <span className="text-xs font-bold text-brand-700">{weekSummary.percentage}% complete</span>
                </div>
              </div>
            )}

            <div className="mt-4 space-y-3">
              {weekTasks.map((task) => (
                <div
                  key={task.id}
                  className={`rounded-2xl border p-4 transition ${
                    task.is_completed ? "border-match-fg/30 bg-match-bg/30" : "border-line bg-white"
                  }`}
                >
                  <div className="flex items-start gap-3">
                    <button
                      type="button"
                      disabled={busyTask === task.id}
                      onClick={() => handleToggle(task)}
                      aria-label={`Mark "${task.title}" as ${task.is_completed ? "incomplete" : "completed"}`}
                      className="mt-0.5 shrink-0 text-brand-700 hover:scale-105 disabled:opacity-50"
                    >
                      {task.is_completed ? (
                        <CheckCircle2 size={22} className="text-match-fg" />
                      ) : (
                        <Circle size={22} className="text-muted" />
                      )}
                    </button>
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-[11px] font-bold text-brand-700">
                          Day {task.day_number} · {TASK_TYPE_LABEL[task.task_type] || task.task_type}
                        </span>
                        {task.skill_name && (
                          <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-ink">
                            {task.skill_name}
                          </span>
                        )}
                      </div>
                      <h4 className={`mt-1.5 font-bold ${task.is_completed ? "line-through text-muted" : "text-ink"}`}>
                        {task.title}
                      </h4>
                      <p className="mt-1 text-sm text-muted">{task.description}</p>

                      {task.topics?.length > 0 && (
                        <div className="mt-2">
                          <p className="text-xs font-bold text-ink">Topics / Deliverables:</p>
                          <ul className="mt-1 list-disc space-y-0.5 pl-5 text-xs text-muted">
                            {task.topics.map((t, idx) => (
                              <li key={idx}>{t}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {task.practice_questions?.length > 0 && (
                        <div className="mt-2">
                          <p className="text-xs font-bold text-ink">Practice Questions:</p>
                          <ul className="mt-1 list-disc space-y-0.5 pl-5 text-xs text-muted">
                            {task.practice_questions.map((q, idx) => (
                              <li key={idx}>{q}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {task.resources?.length > 0 && (
                        <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-brand-700">
                          <BookOpen size={13} aria-hidden />
                          {task.resources.map((res, idx) => (
                            <span key={idx} className="rounded bg-brand-50 px-2 py-0.5 font-medium">
                              {res.title}
                              {res.provider ? ` (${res.provider})` : ""}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* Mini-Projects & Interview / Aptitude / Final Prep */}
          <div className="grid gap-6 lg:grid-cols-2">
            <section className="card p-6">
              <h3 className="text-lg font-bold text-ink">Recommended Mini-Projects</h3>
              <div className="mt-4 space-y-4">
                {(active.mini_projects || []).map((mp, idx) => (
                  <div key={idx} className="rounded-xl border border-line p-4">
                    <h4 className="font-bold text-ink">{mp.title}</h4>
                    <p className="mt-1 text-sm text-muted">{mp.description}</p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {(mp.skills_covered || []).map((s) => (
                        <span key={s} className="rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-semibold text-brand-700">
                          {s}
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </section>

            <section className="card space-y-4 p-6">
              <h3 className="text-lg font-bold text-ink">Interview, Aptitude & Final Prep</h3>
              {[
                { key: "technical", title: "Technical Interview Preparation" },
                { key: "hr", title: "HR Interview Preparation" },
                { key: "aptitude", title: "Aptitude Preparation" },
                { key: "final_application", title: "Final Application Preparation" },
              ].map((sec) => (
                <div key={sec.key}>
                  <h4 className="text-sm font-bold text-brand-700">{sec.title}</h4>
                  <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-muted">
                    {(active.interview_prep?.[sec.key] || []).map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </section>
          </div>
        </>
      )}
    </div>
  );
}

export default function RoadmapPage() {
  return (
    <AppShell title="Preparation Roadmap">
      <Suspense fallback={null}>
        <RoadmapInner />
      </Suspense>
    </AppShell>
  );
}
