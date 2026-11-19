"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { FileSearch, Gauge, Sparkles, Files, Loader2, WifiOff } from "lucide-react";
import AppShell from "@/components/AppShell";
import EmptyState from "@/components/EmptyState";
import { getHistory } from "@/lib/api";
import { formatDate } from "@/lib/format";

function Stat({ icon: Icon, label, value }) {
  return (
    <div className="card flex items-center gap-4 p-5">
      <span className="grid h-11 w-11 place-items-center rounded-xl bg-brand-100 text-brand-700"><Icon size={20} aria-hidden /></span>
      <div><p className="text-sm text-muted">{label}</p><p className="font-display text-2xl font-extrabold">{value}</p></div>
    </div>
  );
}

export default function DashboardPage() {
  const [items, setItems] = useState(null);
  const [offline, setOffline] = useState("");

  useEffect(() => { getHistory().then(setItems).catch((e) => { setOffline(e.message); setItems([]); }); }, []);

  const total = items?.length ?? 0;
  const avg = total ? items.reduce((s, i) => s + Number(i.overall_score), 0) / total : 0;
  const skillsIdentified = items ? items.reduce((s, i) => s + (i.matching_skills?.length || 0) + (i.additional_skills?.length || 0), 0) : 0;
  const chartData = items ? [...items].slice(0, 8).reverse().map((i) => ({ name: i.job_title.slice(0, 14), score: Number(i.overall_score.toFixed(1)) })) : [];

  return (
    <AppShell title="Dashboard" actions={<Link href="/analyze" className="btn-primary"><FileSearch size={16} aria-hidden /> Analyze resume</Link>}>
      <div className="mx-auto max-w-6xl space-y-6">
        <div>
          <h2 className="text-2xl font-bold">Welcome back</h2>
          <p className="text-sm text-muted">Every figure on this page is calculated from your saved analyses.</p>
        </div>

        {offline && (
          <div role="alert" className="flex items-start gap-3 rounded-xl border border-line bg-white px-4 py-3 text-sm">
            <WifiOff size={18} className="mt-0.5 shrink-0 text-muted" aria-hidden />
            <span>{offline} Totals below show zero until the backend is running.</span>
          </div>
        )}

        {items === null ? (
          <p className="flex items-center gap-2 text-muted"><Loader2 className="animate-spin" size={18} aria-hidden /> Loading…</p>
        ) : (
          <>
            <div className="grid gap-4 sm:grid-cols-3">
              <Stat icon={Files} label="Resumes analyzed" value={total} />
              <Stat icon={Gauge} label="Average match score" value={total ? `${avg.toFixed(0)}%` : "–"} />
              <Stat icon={Sparkles} label="Skills identified" value={skillsIdentified} />
            </div>

            {total === 0 ? (
              <EmptyState icon={FileSearch} title="Run your first analysis" text="Upload a resume and paste a job description. Your scores, charts and activity will appear here." href="/analyze" cta="Analyze a resume" />
            ) : (
              <div className="grid gap-6 lg:grid-cols-5">
                <section className="card p-6 lg:col-span-3">
                  <h2 className="text-lg font-bold">Match score by analysis</h2>
                  <div className="mt-4 h-64">
                    <ResponsiveContainer>
                      <BarChart data={chartData} margin={{ top: 8, right: 8, left: -20, bottom: 0 }}>
                        <XAxis dataKey="name" tickLine={false} axisLine={false} />
                        <YAxis domain={[0, 100]} tickLine={false} axisLine={false} />
                        <Tooltip cursor={{ fill: "#f5f3ff" }} formatter={(v) => `${v}%`} />
                        <Bar dataKey="score" name="Overall match" fill="#6a43e6" radius={[8, 8, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </section>
                <section className="card p-6 lg:col-span-2">
                  <h2 className="text-lg font-bold">Recent activity</h2>
                  <ul className="mt-3 divide-y divide-line">
                    {items.slice(0, 5).map((i) => (
                      <li key={i.id}>
                        <Link href={`/results?id=${i.id}`} className="flex items-center justify-between gap-3 py-3 hover:text-brand-700">
                          <span className="min-w-0"><span className="block truncate font-semibold">{i.job_title}</span><span className="text-xs text-muted">{formatDate(i.created_at)}</span></span>
                          <span className="font-display font-bold">{Number(i.overall_score).toFixed(0)}%</span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                  <Link href="/history" className="mt-2 inline-block text-sm font-semibold text-brand-700">View all history</Link>
                </section>
              </div>
            )}
          </>
        )}
      </div>
    </AppShell>
  );
}
