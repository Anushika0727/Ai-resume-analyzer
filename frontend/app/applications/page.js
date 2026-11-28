"use client";
import { useEffect, useState } from "react";
import { ClipboardCheck, ExternalLink, Loader2, Plus, Trash2 } from "lucide-react";
import AppShell from "@/components/AppShell";
import ErrorNotice from "@/components/ErrorNotice";
import EmptyState from "@/components/EmptyState";
import { createApplication, deleteApplication, listApplications, updateApplication } from "@/lib/api";

const STATUSES = ["Interested", "Applied", "Assessment", "Interview Scheduled", "Selected", "Rejected"];

const STATUS_BADGE = {
  Interested: "bg-slate-100 text-ink",
  Applied: "bg-brand-50 text-brand-700",
  Assessment: "bg-amber-100 text-amber-800",
  "Interview Scheduled": "bg-purple-100 text-purple-800",
  Selected: "bg-match-bg text-match-fg",
  Rejected: "bg-miss-bg text-miss-fg",
};

export default function ApplicationsPage() {
  const [apps, setApps] = useState(null);
  const [filterStatus, setFilterStatus] = useState("All");
  const [showAdd, setShowAdd] = useState(false);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const [company, setCompany] = useState("");
  const [jobRole, setJobRole] = useState("");
  const [applyUrl, setApplyUrl] = useState("");
  const [status, setStatus] = useState("Applied");
  const [applicationDate, setApplicationDate] = useState("");
  const [interviewDate, setInterviewDate] = useState("");
  const [notes, setNotes] = useState("");

  async function load(st = filterStatus) {
    setError("");
    try {
      const items = await listApplications(st);
      setApps(items);
    } catch (e) {
      setError(e.message);
      setApps([]);
    }
  }

  useEffect(() => {
    load(filterStatus);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filterStatus]);

  async function handleAdd(e) {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      const created = await createApplication({
        company,
        job_role: jobRole,
        apply_url: applyUrl,
        status,
        application_date: applicationDate,
        interview_date: interviewDate,
        notes,
      });
      setApps((prev) => [created, ...(prev || [])]);
      setCompany("");
      setJobRole("");
      setApplyUrl("");
      setApplicationDate("");
      setInterviewDate("");
      setNotes("");
      setShowAdd(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function patchApp(id, payload) {
    setError("");
    try {
      const updated = await updateApplication(id, payload);
      setApps((prev) => prev.map((a) => (a.id === id ? updated : a)));
    } catch (err) {
      setError(err.message);
    }
  }

  async function removeApp(id) {
    if (!window.confirm("Remove this application from your tracker?")) return;
    try {
      await deleteApplication(id);
      setApps((prev) => prev.filter((a) => a.id !== id));
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <AppShell
      title="Application Tracker"
      actions={
        <button type="button" onClick={() => setShowAdd((s) => !s)} className="btn-primary">
          <Plus size={16} aria-hidden /> Add Application
        </button>
      }
    >
      <div className="mx-auto max-w-6xl space-y-6">
        <ErrorNotice message={error} />

        {/* Status Filter Pills */}
        <div className="flex flex-wrap gap-2">
          {["All", ...STATUSES].map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => setFilterStatus(st)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                filterStatus === st ? "bg-brand-600 text-white" : "border border-line bg-white text-ink hover:bg-slate-50"
              }`}
            >
              {st}
            </button>
          ))}
        </div>

        {showAdd && (
          <form onSubmit={handleAdd} className="card space-y-4 p-6">
            <h2 className="text-lg font-bold">Track New Job Application</h2>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <div>
                <label className="mb-1 block text-xs font-semibold">Company</label>
                <input className="input" required value={company} onChange={(e) => setCompany(e.target.value)} placeholder="Acme Corp" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">Job Role</label>
                <input className="input" required value={jobRole} onChange={(e) => setJobRole(e.target.value)} placeholder="Software Engineer Intern" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">Status</label>
                <select className="input" value={status} onChange={(e) => setStatus(e.target.value)}>
                  {STATUSES.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">Application URL</label>
                <input className="input" type="url" value={applyUrl} onChange={(e) => setApplyUrl(e.target.value)} placeholder="https://..." />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">Application Date</label>
                <input className="input" type="date" value={applicationDate} onChange={(e) => setApplicationDate(e.target.value)} />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">Interview Date</label>
                <input className="input" type="date" value={interviewDate} onChange={(e) => setInterviewDate(e.target.value)} />
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Personal Notes</label>
              <textarea className="input min-h-20" value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Recruiter contact, OA deadline, interview topics…" />
            </div>
            <div className="flex gap-2">
              <button type="submit" className="btn-primary" disabled={saving}>
                {saving ? <Loader2 size={16} className="animate-spin" /> : "Save Application"}
              </button>
              <button type="button" onClick={() => setShowAdd(false)} className="btn-ghost">Cancel</button>
            </div>
          </form>
        )}

        {apps === null ? (
          <p className="flex items-center gap-2 text-muted">
            <Loader2 className="animate-spin" size={18} /> Loading applications…
          </p>
        ) : apps.length === 0 ? (
          <EmptyState
            icon={ClipboardCheck}
            title="No applications tracked yet"
            text="Save opportunities directly from Recommended Jobs or add an application manually to track interviews and notes."
            href="/jobs"
            cta="Explore Recommended Jobs"
          />
        ) : (
          <div className="space-y-4">
            {apps.map((app) => (
              <article key={app.id} className="card p-5">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-lg font-bold text-ink">{app.job_role}</h3>
                      <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATUS_BADGE[app.status] || STATUS_BADGE.Interested}`}>
                        {app.status}
                      </span>
                    </div>
                    <p className="text-sm font-medium text-muted">
                      {app.company}
                      {app.location ? ` · ${app.location}` : ""}
                      {app.salary_text ? ` · ${app.salary_text}` : ""}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    {app.apply_url && (
                      <a href={app.apply_url} target="_blank" rel="noopener noreferrer" className="btn-ghost py-1.5 text-xs">
                        Open Link <ExternalLink size={13} aria-hidden />
                      </a>
                    )}
                    <button
                      type="button"
                      onClick={() => removeApp(app.id)}
                      className="btn-ghost py-1.5 text-xs text-miss-fg"
                      aria-label={`Remove ${app.job_role}`}
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>

                <div className="mt-4 grid gap-3 border-t border-line pt-4 sm:grid-cols-4">
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-muted">Status</label>
                    <select
                      className="input py-1.5 text-xs"
                      value={app.status}
                      onChange={(e) => patchApp(app.id, { status: e.target.value })}
                    >
                      {STATUSES.map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-muted">Application Date</label>
                    <input
                      type="date"
                      className="input py-1.5 text-xs"
                      value={app.application_date || ""}
                      onChange={(e) => patchApp(app.id, { application_date: e.target.value })}
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-muted">Interview Date</label>
                    <input
                      type="date"
                      className="input py-1.5 text-xs"
                      value={app.interview_date || ""}
                      onChange={(e) => patchApp(app.id, { interview_date: e.target.value })}
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-muted">Notes</label>
                    <input
                      type="text"
                      className="input py-1.5 text-xs"
                      defaultValue={app.notes || ""}
                      onBlur={(e) => {
                        if (e.target.value !== (app.notes || "")) patchApp(app.id, { notes: e.target.value });
                      }}
                      placeholder="Add notes…"
                    />
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
