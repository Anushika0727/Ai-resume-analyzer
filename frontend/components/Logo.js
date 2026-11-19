import Link from "next/link";
import { ScanSearch } from "lucide-react";

export default function Logo({ href = "/" }) {
  return (
    <Link href={href} className="flex items-center gap-2.5">
      <span className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-brand-500 to-brand-900 text-white">
        <ScanSearch size={18} aria-hidden />
      </span>
      <span className="leading-tight">
        <span className="block font-display text-lg font-bold">SkillScope</span>
        <span className="block text-[11px] text-muted">Resume–Job Skill Gap Analyzer</span>
      </span>
    </Link>
  );
}
