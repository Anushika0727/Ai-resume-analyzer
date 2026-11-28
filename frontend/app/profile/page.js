"use client";
import { useEffect, useState } from "react";
import { CheckCircle2, Loader2, Plus, RefreshCw, Save, X } from "lucide-react";
import AppShell from "@/components/AppShell";
import ErrorNotice from "@/components/ErrorNotice";
import { getProfile, syncProfileFromResume, updateProfile } from "@/lib/api";
import { useAuth } from "@/components/AuthContext";

function TagInput({ label, values = [], onChange, placeholder }) {
  const [draft, setDraft] = useState("");
  const add = () => {
    const clean = draft.trim();
    if (!clean) return;
    if (!values.includes(clean)) onChange([...values, clean]);
    setDraft("");
  };
  return (
    <div>
      <label className="mb-1.5 block text-sm font-semibold">{label}</label>
      <div className="flex gap-2">
        <input
          className="input"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              add();
            }
          }}
          placeholder={placeholder}
        />
        <button type="button" onClick={add} className="btn-ghost shrink-0">
          <Plus size={16} aria-hidden /> Add
        </button>
      </div>
      {values.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-2">
          {values.map((item) => (
            <span
              key={item}
              className="inline-flex items-center gap-1.5 rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700"
            >
              {item}
              <button
                type="button"
                aria-label={`Remove ${item}`}
                onClick={() => onChange(values.filter((v) => v !== item))}
                className="hover:text-ink"
              >
                <X size={13} />
              </button>
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

function ListTextarea({ label, values = [], onChange, placeholder }) {
  const textVal = (values || []).map((v) => (typeof v === "string" ? v : JSON.stringify(v))).join("\n");
  return (
    <div>
      <label className="mb-1.5 block text-sm font-semibold">{label}</label>
      <textarea
        className="input min-h-24 resize-y"
        value={textVal}
        onChange={(e) =>
          onChange(
            e.target.value
              .split("\n")
              .map((s) => s.trim())
              .filter(Boolean)
          )
        }
        placeholder={placeholder}
      />
      <p className="mt-1 text-xs text-muted">One entry per line.</p>
    </div>
  );
}

export default function ProfilePage() {
  const { refreshAuth } = useAuth();
  const [form, setForm] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState("");
  const [savedMsg, setSavedMsg] = useState("");

  useEffect(() => {
    getProfile()
      .then((p) => setForm(p))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const setField = (k, v) => setForm((prev) => ({ ...prev, [k]: v }));

  async function onSave(e) {
    e.preventDefault();
    setError("");
    setSavedMsg("");
    setSaving(true);
    try {
      const updated = await updateProfile(form);
      setForm(updated);
      setSavedMsg("Your student profile has been saved.");
      refreshAuth();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function onSyncResume() {
    setError("");
    setSavedMsg("");
    setSyncing(true);
    try {
      const updated = await syncProfileFromResume();
      setForm(updated);
      setSavedMsg("Profile synced with details extracted from your latest uploaded resume.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSyncing(false);
    }
  }

  return (
    <AppShell
      title="My Profile"
      actions={
        <button type="button" onClick={onSyncResume} disabled={syncing || loading} className="btn-ghost">
          {syncing ? <Loader2 size={16} className="animate-spin" /> : <RefreshCw size={16} aria-hidden />} Sync from Latest Resume
        </button>
      }
    >
      <div className="mx-auto max-w-5xl space-y-6">
        <ErrorNotice message={error} />
        {savedMsg && (
          <div className="flex items-center gap-2 rounded-xl bg-match-bg px-4 py-3 text-sm font-medium text-match-fg">
            <CheckCircle2 size={18} aria-hidden /> {savedMsg}
          </div>
        )}

        {loading || !form ? (
          <p className="flex items-center gap-2 text-muted">
            <Loader2 className="animate-spin" size={18} /> Loading profile…
          </p>
        ) : (
          <form onSubmit={onSave} className="space-y-6">
            <section className="card p-6">
              <h2 className="text-lg font-bold text-ink">Personal & Academic Information</h2>
              <div className="mt-4 grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1.5 block text-sm font-semibold">Full Name</label>
                  <input className="input" required value={form.full_name || ""} onChange={(e) => setField("full_name", e.target.value)} />
                </div>
                <div>
                  <label className="mb-1.5 block text-sm font-semibold">Email</label>
                  <input className="input" type="email" required value={form.email || ""} onChange={(e) => setField("email", e.target.value)} />
                </div>
                <div>
                  <label className="mb-1.5 block text-sm font-semibold">Phone Number <span className="font-normal text-muted">(optional)</span></label>
                  <input className="input" value={form.phone || ""} onChange={(e) => setField("phone", e.target.value)} placeholder="+91 98765 43210" />
                </div>
                <div>
                  <label className="mb-1.5 block text-sm font-semibold">University / Institution</label>
                  <input className="input" value={form.education || ""} onChange={(e) => setField("education", e.target.value)} placeholder="State Institute of Technology" />
                </div>
                <div>
                  <label className="mb-1.5 block text-sm font-semibold">Degree</label>
                  <input className="input" value={form.degree || ""} onChange={(e) => setField("degree", e.target.value)} placeholder="B.Tech / B.S. / MCA" />
                </div>
                <div>
                  <label className="mb-1.5 block text-sm font-semibold">Specialization</label>
                  <input className="input" value={form.specialization || ""} onChange={(e) => setField("specialization", e.target.value)} placeholder="Computer Science & Engineering" />
                </div>
                <div>
                  <label className="mb-1.5 block text-sm font-semibold">Graduation Year</label>
                  <input className="input" value={form.graduation_year || ""} onChange={(e) => setField("graduation_year", e.target.value)} placeholder="2026" />
                </div>
                <div>
                  <label className="mb-1.5 block text-sm font-semibold">CGPA / GPA</label>
                  <input className="input" value={form.cgpa || ""} onChange={(e) => setField("cgpa", e.target.value)} placeholder="8.5 / 10" />
                </div>
              </div>
            </section>

            <section className="card space-y-5 p-6">
              <h2 className="text-lg font-bold text-ink">Skills & Portfolio</h2>
              <TagInput
                label="Technical Skills"
                values={form.technical_skills || []}
                onChange={(v) => setField("technical_skills", v)}
                placeholder="e.g., Python, React, PostgreSQL, Docker"
              />
              <TagInput
                label="Soft Skills"
                values={form.soft_skills || []}
                onChange={(v) => setField("soft_skills", v)}
                placeholder="e.g., Communication, Problem Solving, Teamwork"
              />
              <ListTextarea
                label="Projects"
                values={form.projects || []}
                onChange={(v) => setField("projects", v)}
                placeholder="Built an AI Resume Analyzer using Flask, Next.js, and Scikit-learn"
              />
              <ListTextarea
                label="Internships"
                values={form.internships || []}
                onChange={(v) => setField("internships", v)}
                placeholder="Backend Engineering Intern at Acme Labs (May–Jul 2025)"
              />
              <ListTextarea
                label="Certifications"
                values={form.certifications || []}
                onChange={(v) => setField("certifications", v)}
                placeholder="AWS Certified Cloud Practitioner"
              />
            </section>

            <section className="card p-6">
              <h2 className="text-lg font-bold text-ink">Career Preferences</h2>
              <div className="mt-4 grid gap-5 sm:grid-cols-2">
                <TagInput
                  label="Preferred Job Roles"
                  values={form.preferred_roles || []}
                  onChange={(v) => setField("preferred_roles", v)}
                  placeholder="e.g., Backend Developer, Software Engineer Intern"
                />
                <TagInput
                  label="Preferred Locations"
                  values={form.preferred_locations || []}
                  onChange={(v) => setField("preferred_locations", v)}
                  placeholder="e.g., Remote, Bengaluru, Hyderabad"
                />
                <div>
                  <label className="mb-1.5 block text-sm font-semibold">Preferred Salary / Stipend</label>
                  <input className="input" value={form.preferred_salary || ""} onChange={(e) => setField("preferred_salary", e.target.value)} placeholder="e.g., 25,000/mo or 8 LPA" />
                </div>
                <div>
                  <label className="mb-1.5 block text-sm font-semibold">Experience Level</label>
                  <select className="input" value={form.experience_level || "fresher"} onChange={(e) => setField("experience_level", e.target.value)}>
                    <option value="student">Student / Internship Seeker</option>
                    <option value="fresher">Fresher / New Graduate</option>
                    <option value="entry">Entry Level (0–2 yrs)</option>
                    <option value="junior">Junior (1–3 yrs)</option>
                    <option value="mid">Mid-Level (3+ yrs)</option>
                  </select>
                </div>
              </div>
            </section>

            <div className="flex justify-end">
              <button type="submit" className="btn-primary px-6 py-3" disabled={saving}>
                {saving ? <><Loader2 className="animate-spin" size={18} /> Saving…</> : <><Save size={18} aria-hidden /> Save Profile</>}
              </button>
            </div>
          </form>
        )}
      </div>
    </AppShell>
  );
}
