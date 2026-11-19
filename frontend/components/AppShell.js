"use client";
import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, FileSearch, History, Route, Settings, Menu, X } from "lucide-react";
import Logo from "./Logo";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/analyze", label: "Analyze Resume", icon: FileSearch },
  { href: "/history", label: "Analysis History", icon: History },
  { href: "/roadmap", label: "Learning Roadmap", icon: Route },
  { href: "/settings", label: "Settings", icon: Settings },
];

export default function AppShell({ title, actions, children }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  const nav = (
    <nav className="mt-8 flex flex-col gap-1" aria-label="Main">
      {NAV.map(({ href, label, icon: Icon }) => {
        const active = pathname === href || (href === "/analyze" && pathname === "/results");
        return (
          <Link
            key={href}
            href={href}
            onClick={() => setOpen(false)}
            aria-current={active ? "page" : undefined}
            className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition ${
              active ? "bg-brand-100 text-brand-700" : "text-muted hover:bg-brand-50 hover:text-ink"
            }`}
          >
            <Icon size={18} aria-hidden /> {label}
          </Link>
        );
      })}
    </nav>
  );

  return (
    <div className="min-h-screen lg:flex">
      <aside className="hidden w-64 shrink-0 border-r border-line bg-white px-5 py-6 lg:block">
        <Logo href="/" />
        {nav}
      </aside>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button aria-label="Close menu" className="absolute inset-0 bg-ink/40" onClick={() => setOpen(false)} />
          <aside className="absolute left-0 top-0 h-full w-72 bg-white px-5 py-6">
            <div className="flex items-start justify-between">
              <Logo href="/" />
              <button aria-label="Close menu" onClick={() => setOpen(false)}><X size={20} /></button>
            </div>
            {nav}
          </aside>
        </div>
      )}

      <div className="min-w-0 flex-1">
        <header className="flex items-center justify-between gap-3 border-b border-line bg-white/80 px-4 py-4 backdrop-blur sm:px-8">
          <div className="flex items-center gap-3">
            <button className="lg:hidden" aria-label="Open menu" onClick={() => setOpen(true)}><Menu size={22} /></button>
            <h1 className="text-xl font-bold sm:text-2xl">{title}</h1>
          </div>
          <div className="flex items-center gap-2">{actions}</div>
        </header>
        <main className="px-4 py-6 sm:px-8 sm:py-8">{children}</main>
      </div>
    </div>
  );
}
