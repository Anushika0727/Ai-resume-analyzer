import Link from "next/link";

export default function EmptyState({ icon: Icon, title, text, href, cta }) {
  return (
    <div className="card flex flex-col items-center px-6 py-14 text-center">
      {Icon && (
        <span className="mb-4 grid h-12 w-12 place-items-center rounded-2xl bg-brand-100 text-brand-700">
          <Icon size={22} aria-hidden />
        </span>
      )}
      <h2 className="text-lg font-bold">{title}</h2>
      <p className="mt-1 max-w-md text-sm text-muted">{text}</p>
      {href && <Link href={href} className="btn-primary mt-5">{cta}</Link>}
    </div>
  );
}
