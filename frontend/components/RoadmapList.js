import { Clock3, BookOpen } from "lucide-react";

const GROUPS = [
  { key: "high", label: "High priority", badge: "bg-miss-bg text-miss-fg" },
  { key: "medium", label: "Medium priority", badge: "bg-amber-100 text-amber-800" },
  { key: "low", label: "Low priority", badge: "bg-extra-bg text-extra-fg" },
];

export default function RoadmapList({ roadmap = [] }) {
  if (!roadmap.length) {
    return <p className="card p-6 text-sm text-muted">No missing skills were found, so there is nothing to add to the roadmap.</p>;
  }
  return (
    <div className="space-y-8">
      {GROUPS.map((g) => {
        const items = roadmap.filter((r) => r.priority === g.key);
        if (!items.length) return null;
        return (
          <section key={g.key}>
            <h2 className="mb-3 text-lg font-bold">{g.label} <span className="text-sm font-semibold text-muted">({items.length})</span></h2>
            <div className="grid gap-4 md:grid-cols-2">
              {items.map((r) => (
                <article key={r.skill} className="card p-5">
                  <div className="flex items-start justify-between gap-3">
                    <h3 className="text-lg font-bold">{r.skill}</h3>
                    <span className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-semibold ${g.badge}`}>{g.label}</span>
                  </div>
                  <p className="mt-2 text-sm text-muted">{r.why}</p>
                  {r.topics?.length > 0 && (
                    <div className="mt-4">
                      <p className="text-sm font-semibold">Topics to learn</p>
                      <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm text-muted">{r.topics.map((t) => <li key={t}>{t}</li>)}</ul>
                    </div>
                  )}
                  {r.resources?.length > 0 && (
                    <div className="mt-4">
                      <p className="flex items-center gap-1.5 text-sm font-semibold"><BookOpen size={14} aria-hidden /> Beginner resources</p>
                      <ul className="mt-1 space-y-0.5 text-sm text-muted">{r.resources.map((x) => <li key={x.title}>{x.title}{x.provider ? ` (${x.provider})` : ""}</li>)}</ul>
                    </div>
                  )}
                  {r.duration && <p className="mt-4 flex items-center gap-1.5 text-sm font-semibold text-brand-700"><Clock3 size={14} aria-hidden /> About {r.duration}</p>}
                </article>
              ))}
            </div>
          </section>
        );
      })}
    </div>
  );
}
