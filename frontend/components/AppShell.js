"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  LayoutDashboard,
  UserCircle,
  FileSearch,
  Briefcase,
  Route,
  TrendingUp,
  ClipboardCheck,
  Settings,
  LogOut,
  Menu,
  X,
  Loader2,
} from "lucide-react";
import Logo from "./Logo";
import { useAuth } from "./AuthContext";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/profile", label: "My Profile", icon: UserCircle },
  { href: "/analyze", label: "Resume Analyzer", icon: FileSearch },
  { href: "/jobs", label: "Recommended Jobs", icon: Briefcase },
  { href: "/roadmap", label: "Preparation Roadmap", icon: Route },
  { href: "/progress", label: "My Progress", icon: TrendingUp },
  { href: "/applications", label: "Application Tracker", icon: ClipboardCheck },
  { href: "/settings", label: "Settings", icon: Settings },
];

export default function AppShell({ title, actions, children }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!loading && !user) {
      const next = pathname ? `?next=${encodeURIComponent(pathname)}` : "";
      router.replace(`/login${next}`);
    }
  }, [loading, user, pathname, router]);

  async function handleLogout() {
    await logout();
    router.replace("/login");
  }

  if (loading || !user) {
    return (
      <div className="grid min-h-screen place-items-center bg-canvas">
        <div className="flex items-center gap-2.5 text-sm font-medium text-muted">
          <Loader2 className="animate-spin text-brand-600" size={20} aria-hidden />
          <span>{loading ? "Loading your workspace…" : "Redirecting to sign in…"}</span>
        </div>
      </div>
    );
  }

  const navContent = (
    <div className="flex h-full flex-col justify-between">
      <div>
        <Logo href="/dashboard" />
        <nav className="mt-7 flex flex-col gap-1" aria-label="Main">
          {NAV.map(({ href, label, icon: Icon }) => {
            const active =
              pathname === href ||
              (href === "/analyze" && (pathname === "/results" || pathname === "/history")) ||
              (href === "/jobs" && pathname?.startsWith("/jobs/"));
            return (
              <Link
                key={href}
                href={href}
                onClick={() => setOpen(false)}
                aria-current={active ? "page" : undefined}
                className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition ${
                  active ? "bg-brand-50 text-brand-700 ring-1 ring-brand-200/80" : "text-muted hover:bg-slate-100 hover:text-ink"
                }`}
              >
                <Icon size={18} aria-hidden /> {label}
              </Link>
            );
          })}
        </nav>
      </div>

      <div className="mt-6 border-t border-line pt-4">
        <div className="mb-3 px-2">
          <p className="truncate text-sm font-semibold text-ink">{user.full_name}</p>
          <p className="truncate text-xs text-muted">{user.email}</p>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold text-miss-fg transition hover:bg-miss-bg"
        >
          <LogOut size={18} aria-hidden /> Logout
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-canvas lg:flex">
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 border-r border-line bg-white px-4 py-6 lg:block">
        {navContent}
      </aside>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button aria-label="Close menu" className="absolute inset-0 bg-ink/40" onClick={() => setOpen(false)} />
          <aside className="absolute left-0 top-0 h-full w-72 bg-white px-5 py-6">
            <div className="mb-4 flex justify-end">
              <button aria-label="Close menu" onClick={() => setOpen(false)}>
                <X size={20} />
              </button>
            </div>
            {navContent}
          </aside>
        </div>
      )}

      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-line bg-white/90 px-4 py-3.5 backdrop-blur sm:px-8">
          <div className="flex items-center gap-3">
            <button className="rounded-lg p-1.5 hover:bg-slate-100 lg:hidden" aria-label="Open menu" onClick={() => setOpen(true)}>
              <Menu size={22} />
            </button>
            <h1 className="text-xl font-bold text-ink sm:text-2xl">{title}</h1>
          </div>
          <div className="flex flex-wrap items-center gap-2">{actions}</div>
        </header>
        <main className="px-4 py-6 sm:px-8 sm:py-8">{children}</main>
      </div>
    </div>
  );
}
