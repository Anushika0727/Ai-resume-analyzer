"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Loader2, Trash2, History as HistoryIcon, Eye } from "lucide-react";
import AppShell from "@/components/AppShell";
import ErrorNotice from "@/components/ErrorNotice";
import EmptyState from "@/components/EmptyState";
import { deleteAnalysis, getHistory } from "@/lib/api";
import { formatDate } from "@/lib/format";

export default function HistoryPage() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => { getHistory().then(setItems).catch((e) => { setError(e.message); setItems([]); }); }, []);

  async function remove(item) {
    if (!window.confirm(`Delete the analysis for ${item.job_title}? This cannot be undone.`)) return;
    try {
      await deleteAnalysis(item.id);
      setItems((prev) => prev.filter((x) => x.id !== item.id));
    } catch (e) { setError(e.message); }
  }

  return (
    <AppShell title="Analysis history" actions={<Link href="/analyze" className="btn-primary">New analysis</Link>}>
      <div className="mx-auto max-w-5xl space-y-4">
        <ErrorNotice message={error} />
        {items === null ? (
          <p className="flex items-center gap-2 text-muted"><Loader2 className="animate-spin" size={18} aria-hidden /> Loading history…</p>
        ) : items.length === 0 && !error ? (
          <EmptyState icon={HistoryIcon} title="No analyses yet" text="Every analysis you run is saved here so you can revisit the report later." href="/analyze" cta="Analyze a resume" />
        ) : (
          <div className="card divide-y divide-line">
            {items.map((i) => (
              <div key={i.id} className="flex flex-wrap items-center gap-4 p-4">
                <div className="min-w-0 flex-1">
                  <p className="truncate font-semibold">{i.job_title}</p>
                  <p className="truncate text-sm text-muted">{i.company || "No company"} · {formatDate(i.created_at)}</p>
                </div>
                <div className="text-right">
                  <p className="font-display text-2xl font-extrabold">{Number(i.overall_score).toFixed(0)}%</p>
                  <p className="text-xs text-muted">overall match</p>
                </div>
                <div className="flex gap-2">
                  <Link href={`/results?id=${i.id}`} className="btn-ghost"><Eye size={16} aria-hidden /> View report</Link>
                  <button onClick={() => remove(i)} className="btn-ghost text-miss-fg" aria-label={`Delete analysis for ${i.job_title}`}><Trash2 size={16} aria-hidden /></button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
