"use client";
import { useEffect, useState } from "react";
import { CheckCircle2, XCircle, Loader2, RefreshCw } from "lucide-react";
import AppShell from "@/components/AppShell";
import { API_BASE, getHealth } from "@/lib/api";

export default function SettingsPage() {
  const [status, setStatus] = useState("checking");

  const check = () => {
    setStatus("checking");
    getHealth().then(() => setStatus("online")).catch(() => setStatus("offline"));
  };
  useEffect(check, []);

  return (
    <AppShell title="Settings">
      <div className="mx-auto max-w-2xl space-y-6">
        <section className="card p-6">
          <h2 className="text-lg font-bold">Backend connection</h2>
          <dl className="mt-4 space-y-3 text-sm">
            <div className="flex justify-between gap-4"><dt className="text-muted">API address</dt><dd className="font-semibold">{API_BASE}</dd></div>
            <div className="flex justify-between gap-4">
              <dt className="text-muted">Status</dt>
              <dd className="flex items-center gap-1.5 font-semibold">
                {status === "checking" && <><Loader2 size={16} className="animate-spin" aria-hidden /> Checking…</>}
                {status === "online" && <><CheckCircle2 size={16} className="text-match-fg" aria-hidden /> Online</>}
                {status === "offline" && <><XCircle size={16} className="text-miss-fg" aria-hidden /> Not reachable</>}
              </dd>
            </div>
          </dl>
          <button onClick={check} className="btn-ghost mt-5"><RefreshCw size={16} aria-hidden /> Check again</button>
          <p className="mt-4 text-xs text-muted">To change the address, set NEXT_PUBLIC_API_URL in frontend/.env.local and restart the dev server.</p>
        </section>
      </div>
    </AppShell>
  );
}
