import Link from "next/link";
import { UploadCloud, GitCompareArrows, Route, FileText, Sparkles, ScanSearch, Gauge, GraduationCap, ShieldCheck, Clock3, BadgeCheck } from "lucide-react";
import Logo from "@/components/Logo";

const STEPS = [
  { icon: UploadCloud, title: "Upload your resume", text: "Add a PDF or DOCX. Text is extracted on the server and never sent to a third-party AI service." },
  { icon: GitCompareArrows, title: "Paste the job description", text: "SkillScope reads the requirements and builds a list of the skills the role asks for." },
  { icon: Route, title: "Get your gap report", text: "See matching, missing and additional skills, plus a learning roadmap ranked by priority." },
];

const FEATURES = [
  { icon: FileText, title: "Resume parsing", text: "Reads text from PDF and DOCX files and reports clearly when a file is scanned or unreadable." },
  { icon: Sparkles, title: "NLP skill extraction", text: "Matches skills and their common aliases against an extendable taxonomy, grouped by category." },
  { icon: Gauge, title: "Two separate scores", text: "Text similarity (TF-IDF and cosine) and skill match percentage are shown side by side, never blended silently." },
  { icon: GraduationCap, title: "Learning roadmap", text: "Every missing skill gets a priority, topics to study, beginner resources and a time estimate." },
];

const BENEFITS = [
  { icon: ShieldCheck, text: "Runs locally with no paid APIs or keys." },
  { icon: Clock3, text: "Know what to learn first, not just what is missing." },
  { icon: BadgeCheck, text: "Every number comes from your own uploaded data." },
];

export default function Landing() {
  return (
    <div>
      <header className="sticky top-0 z-30 border-b border-line bg-white/85 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3 sm:px-6">
          <Logo />
          <nav className="hidden items-center gap-7 text-sm font-semibold text-muted md:flex" aria-label="Main">
            <a href="#how" className="hover:text-ink">How it works</a>
            <a href="#features" className="hover:text-ink">Features</a>
            <a href="#benefits" className="hover:text-ink">Benefits</a>
            <Link href="/dashboard" className="hover:text-ink">Dashboard</Link>
          </nav>
          <Link href="/analyze" className="btn-primary">Get started</Link>
        </div>
      </header>

      <section className="bg-gradient-to-b from-brand-50 to-canvas">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:py-24">
          <div>
            <h1 className="text-4xl font-extrabold leading-[1.08] sm:text-5xl lg:text-6xl">
              Optimize your resume. Bridge your skill gaps.
            </h1>
            <p className="mt-5 max-w-lg text-lg text-muted">
              Upload your resume, paste a job description, and see exactly which skills you already have, which you are missing, and what to learn next.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/analyze" className="btn-primary px-6 py-3 text-base">Get started</Link>
              <a href="#how" className="btn-ghost px-6 py-3 text-base">See how it works</a>
            </div>
          </div>

          {/* Static illustration of the report layout, clearly labelled as an example */}
          <div className="card relative p-6" aria-label="Illustrative example of an analysis report">
            <span className="absolute right-4 top-4 rounded-full bg-brand-100 px-2.5 py-1 text-xs font-semibold text-brand-700">Illustrative example</span>
            <div className="flex items-center gap-5">
              <div className="grid h-24 w-24 shrink-0 place-items-center rounded-full border-[10px] border-brand-200 border-t-brand-600 font-display text-xl font-extrabold">72%</div>
              <div>
                <p className="font-display text-lg font-bold">Frontend Developer</p>
                <p className="text-sm text-muted">Text similarity 68% · Skill match 75%</p>
              </div>
            </div>
            <div className="mt-6 space-y-4 text-sm">
              <div><p className="mb-2 font-semibold">Matching</p><div className="flex flex-wrap gap-2">{["React", "JavaScript", "Git"].map(s => <span key={s} className="rounded-full bg-match-bg px-3 py-1 font-semibold text-match-fg">{s}</span>)}</div></div>
              <div><p className="mb-2 font-semibold">Missing</p><div className="flex flex-wrap gap-2">{["TypeScript", "Docker"].map(s => <span key={s} className="rounded-full bg-miss-bg px-3 py-1 font-semibold text-miss-fg">{s}</span>)}</div></div>
              <div><p className="mb-2 font-semibold">Additional</p><div className="flex flex-wrap gap-2">{["Python", "MySQL"].map(s => <span key={s} className="rounded-full bg-extra-bg px-3 py-1 font-semibold text-extra-fg">{s}</span>)}</div></div>
            </div>
          </div>
        </div>
      </section>

      <section id="how" className="mx-auto max-w-6xl scroll-mt-20 px-4 py-16 sm:px-6">
        <h2 className="text-3xl font-extrabold">How it works</h2>
        <ol className="mt-8 grid gap-5 md:grid-cols-3">
          {STEPS.map(({ icon: Icon, title, text }, i) => (
            <li key={title} className="card p-6">
              <div className="flex items-center gap-3">
                <span className="grid h-10 w-10 place-items-center rounded-xl bg-brand-100 text-brand-700"><Icon size={20} aria-hidden /></span>
                <span className="text-sm font-semibold text-muted">Step {i + 1}</span>
              </div>
              <h3 className="mt-4 text-lg font-bold">{title}</h3>
              <p className="mt-1 text-sm text-muted">{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section id="features" className="scroll-mt-20 bg-white py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="text-3xl font-extrabold">What you get</h2>
          <div className="mt-8 grid gap-5 sm:grid-cols-2">
            {FEATURES.map(({ icon: Icon, title, text }) => (
              <div key={title} className="flex gap-4 rounded-2xl border border-line p-5">
                <Icon className="mt-1 shrink-0 text-brand-600" size={22} aria-hidden />
                <div><h3 className="font-bold">{title}</h3><p className="mt-1 text-sm text-muted">{text}</p></div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="benefits" className="mx-auto max-w-6xl scroll-mt-20 px-4 py-16 sm:px-6">
        <h2 className="text-3xl font-extrabold">Why students use it</h2>
        <ul className="mt-8 grid gap-4 md:grid-cols-3">
          {BENEFITS.map(({ icon: Icon, text }) => (
            <li key={text} className="card flex items-center gap-3 p-5 text-sm font-semibold">
              <Icon className="shrink-0 text-brand-600" size={20} aria-hidden /> {text}
            </li>
          ))}
        </ul>
        <div className="mt-10 rounded-2xl bg-gradient-to-br from-brand-600 to-brand-900 p-8 text-white">
          <h3 className="text-2xl font-bold">Ready to see your gaps?</h3>
          <p className="mt-1 text-brand-100">It takes under a minute.</p>
          <Link href="/analyze" className="btn mt-5 bg-white text-brand-700 hover:bg-brand-50">Analyze my resume</Link>
        </div>
      </section>

      <footer className="border-t border-line bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-8 text-sm text-muted sm:px-6 md:flex-row md:items-center md:justify-between">
          <div>
            <p className="font-display font-bold text-ink">SkillScope</p>
            <p>Final-year Computer Science academic project. Scores are indicative and do not predict hiring outcomes.</p>
          </div>
          <nav className="flex gap-5 font-semibold" aria-label="Footer">
            <Link href="/dashboard">Dashboard</Link>
            <Link href="/analyze">Analyze</Link>
            <Link href="/history">History</Link>
          </nav>
        </div>
      </footer>
    </div>
  );
}
