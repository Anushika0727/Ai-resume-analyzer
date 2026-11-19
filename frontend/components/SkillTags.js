const TONES = {
  match: "bg-match-bg text-match-fg",
  missing: "bg-miss-bg text-miss-fg",
  extra: "bg-extra-bg text-extra-fg",
};

export default function SkillTags({ skills = [], tone = "match", emptyText = "None found." }) {
  if (!skills.length) return <p className="text-sm text-muted">{emptyText}</p>;
  return (
    <ul className="flex flex-wrap gap-2">
      {skills.map((s) => (
        <li key={s} className={`rounded-full px-3 py-1 text-sm font-semibold ${TONES[tone]}`}>{s}</li>
      ))}
    </ul>
  );
}
