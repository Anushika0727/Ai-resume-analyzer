import Link from "next/link";
import { Compass } from "lucide-react";

export default function Logo({ href = "/" }) {
  return (
    <Link href={href} className="flex items-center gap-2.5">
      <span className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-brand-500 to-brand-900 text-white shadow-sm">
        <Compass size={19} aria-hidden />
      </span>
      <span className="leading-tight">
        <span className="block font-display text-lg font-bold text-ink">SkillScope</span>
        <span className="block text-[11px] font-medium text-muted">AI Career Companion</span>
      </span>
    </Link>
  );
}
