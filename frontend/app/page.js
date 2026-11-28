import Link from "next/link";
import {
  UploadCloud,
  Briefcase,
  Route,
  FileText,
  Sparkles,
  Gauge,
  ClipboardCheck,
  ShieldCheck,
  Clock3,
  BadgeCheck,
} from "lucide-react";
import Logo from "@/components/Logo";

const STEPS = [
  {
    icon: UploadCloud,
    title: "Analyze your resume",
    text: "Upload your PDF or DOCX resume to extract skills, education, projects, internships, and ATS improvements.",
  },
  {
    icon: Briefcase,
    title: "Discover real matching jobs",
    text: "Automatically match against live internships, fresher roles, and remote opportunities from real job APIs.",
  },
  {
    icon: Route,
    title: "Follow your 4–12 week roadmap",
    text: "Generate a task-tracked preparation plan, monitor 3 readiness scores, and track every application.",
  },
];

const FEATURES = [
  {
    icon: FileText,
    title: "Structured resume & ATS audit",
    text: "Extracts contact details, education, projects, experience, internships, certifications, and ATS recommendations.",
  },
  {
    icon: Sparkles,
    title: "Smart job compatibility engine",
    text: "Ranks real listings by skills similarity, education fit, experience compatibility, project relevance, and eligibility.",
  },
  {
    icon: Gauge,
    title: "Three separate readiness scores",
    text: "Shows Resume Match, Eligibility, and Preparation Readiness clearly without claiming hiring probabilities.",
  },
  {
    icon: ClipboardCheck,
    title: "Roadmaps & application tracker",
    text: "Interactive 4, 8, or 12-week plans with daily tasks, weekly tests, interview prep, and application status tracking.",
  },
];

const BENEFITS = [
  { icon: ShieldCheck, text: "Private per-student accounts with isolated history." },
  { icon: Clock3, text: "Real external job listings—never fabricated roles." },
  { icon: BadgeCheck, text: "Actionable weekly tasks tied to your exact skill gaps." },
];

export default function Landing() {
  return (
    <div>
      <header className="sticky top-0 z-30 border-b border-line bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3 sm:px-6">
          <Logo />
          <nav className="hidden items-center gap-7 text-sm font-semibold text-muted md:flex" aria-label="Main">
            <a href="#how" className="hover:text-ink">How it works</a>
            <a href="#features" className="hover:text-ink">Features</a>
            <a href="#benefits" className="hover:text-ink">Benefits</a>
            <Link href="/login" className="hover:text-ink">Sign in</Link>
          </nav>
          <div className="flex items-center gap-2">
            <Link href="/login" className="btn-ghost hidden sm:inline-flex">Sign in</Link>
            <Link href="/register" className="btn-primary">Get started</Link>
          </div>
        </div>
      </header>

      <section className="bg-gradient-to-b from-brand-50 to-canvas">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:py-24">
          <div>
            <span className="inline-flex items-center rounded-full bg-brand-100 px-3 py-1 text-xs font-semibold text-brand-700">
              AI Career Companion for Students & Job Seekers
            </span>
            <h1 className="mt-4 text-4xl font-extrabold leading-[1.08] text-ink sm:text-5xl lg:text-6xl">
              From resume analysis to job readiness.
            </h1>
            <p className="mt-5 max-w-lg text-lg text-muted">
              Audit your resume, match with real internships and fresher jobs, follow a personalized 4–12 week preparation roadmap, and track every application in one workspace.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/register" className="btn-primary px-6 py-3 text-base">Create free account</Link>
              <Link href="/login" className="btn-ghost px-6 py-3 text-base">Sign in to dashboard</Link>
            </div>
          </div>

          <div className="card relative p-6" aria-label="Illustrative example of career readiness">
            <span className="absolute right-4 top-4 rounded-full bg-brand-100 px-2.5 py-1 text-xs font-semibold text-brand-700">
              Illustrative preview
            </span>
            <div className="flex items-center gap-5">
              <div className="grid h-24 w-24 shrink-0 place-items-center rounded-full border-[10px] border-brand-200 border-t-brand-600 font-display text-xl font-extrabold text-ink">
                78%
              </div>
              <div>
                <p className="font-display text-lg font-bold text-ink">Backend Developer Intern</p>
                <p className="text-sm text-muted">Resume match 76% · Eligibility 90% · Prep 68%</p>
              </div>
            </div>
            <div className="mt-6 space-y-4 text-sm">
              <div>
                <p className="mb-2 font-semibold">Matching skills</p>
                <div className="flex flex-wrap gap-2">
                  {["Python", "Flask", "PostgreSQL", "Git"].map((s) => (
                    <span key={s} className="rounded-full bg-match-bg px-3 py-1 font-semibold text-match-fg">{s}</span>
                  ))}
                </div>
              </div>
              <div>
                <p className="mb-2 font-semibold">Missing skills (in your 4-week roadmap)</p>
                <div className="flex flex-wrap gap-2">
                  {["Docker", "Redis"].map((s) => (
                    <span key={s} className="rounded-full bg-miss-bg px-3 py-1 font-semibold text-miss-fg">{s}</span>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="how" className="mx-auto max-w-6xl scroll-mt-20 px-4 py-16 sm:px-6">
        <h2 className="text-3xl font-extrabold text-ink">How it works</h2>
        <ol className="mt-8 grid gap-5 md:grid-cols-3">
          {STEPS.map(({ icon: Icon, title, text }, i) => (
            <li key={title} className="card p-6">
              <div className="flex items-center gap-3">
                <span className="grid h-10 w-10 place-items-center rounded-xl bg-brand-100 text-brand-700">
                  <Icon size={20} aria-hidden />
                </span>
                <span className="text-sm font-semibold text-muted">Step {i + 1}</span>
              </div>
              <h3 className="mt-4 text-lg font-bold text-ink">{title}</h3>
              <p className="mt-1 text-sm text-muted">{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section id="features" className="scroll-mt-20 bg-white py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="text-3xl font-extrabold text-ink">Complete career platform</h2>
          <div className="mt-8 grid gap-5 sm:grid-cols-2">
            {FEATURES.map(({ icon: Icon, title, text }) => (
              <div key={title} className="flex gap-4 rounded-2xl border border-line p-5">
                <Icon className="mt-1 shrink-0 text-brand-600" size={22} aria-hidden />
                <div>
                  <h3 className="font-bold text-ink">{title}</h3>
                  <p className="mt-1 text-sm text-muted">{text}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="benefits" className="mx-auto max-w-6xl scroll-mt-20 px-4 py-16 sm:px-6">
        <h2 className="text-3xl font-extrabold text-ink">Built for transparent career prep</h2>
        <ul className="mt-8 grid gap-4 md:grid-cols-3">
          {BENEFITS.map(({ icon: Icon, text }) => (
            <li key={text} className="card flex items-center gap-3 p-5 text-sm font-semibold text-ink">
              <Icon className="shrink-0 text-brand-600" size={20} aria-hidden /> {text}
            </li>
          ))}
        </ul>
        <div className="mt-10 rounded-2xl bg-gradient-to-br from-brand-600 to-brand-900 p-8 text-white">
          <h3 className="text-2xl font-bold">Ready to launch your career companion?</h3>
          <p className="mt-1 text-brand-100">Upload your resume and unlock real job matches and a personalized study plan.</p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Link href="/register" className="btn bg-white text-brand-700 hover:bg-brand-50">Create account</Link>
            <Link href="/login" className="btn border border-white/30 text-white hover:bg-white/10">Sign in</Link>
          </div>
        </div>
      </section>

      <footer className="border-t border-line bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-8 text-sm text-muted sm:px-6 md:flex-row md:items-center md:justify-between">
          <div>
            <p className="font-display font-bold text-ink">SkillScope — AI Career Companion</p>
            <p>Scores reflect profile alignment and preparation progress, never guaranteed hiring probabilities.</p>
          </div>
          <nav className="flex gap-5 font-semibold" aria-label="Footer">
            <Link href="/dashboard">Dashboard</Link>
            <Link href="/jobs">Jobs</Link>
            <Link href="/analyze">Resume Analyzer</Link>
          </nav>
        </div>
      </footer>
    </div>
  );
}
