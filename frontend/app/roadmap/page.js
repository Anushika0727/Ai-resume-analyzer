"use client";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Loader2, Route } from "lucide-react";
import AppShell from "@/components/AppShell";
import RoadmapList from "@/components/RoadmapList";
import ErrorNotice from "@/components/ErrorNotice";
import EmptyState from "@/components/EmptyState";
import { getAnalysis, getHistory } from "@/lib/api";

function Roadmap() {
  const id = useSearchParams().get("id");
  const [a, setA] = useState(null);
  const [state, setState] = useState("loading");
  const [error, setError] = useState("");

  useEffect(() => {
    (async () => {
      try {
        let target = id;
        if (!target) {
          const history = await getHistory();
          if (!history.length) { setState("empty"); return; }
          target = history[0].id; // history is newest first
        }
        setA(await getAnalysis(target));
        setState("ready");
      } catch (e) { setError(e.message); setState("error"); }
    })();
  }, [id]);

  if (state === "loading") return <p className="flex items-center gap-2 text-muted"><Loader2 className="animate-spin" size={18} aria-hidden /> Loading roadmap…</p>;
  if (state === "error") return <ErrorNotice message={error} />;
  if (state === "empty") return <EmptyState icon={Route} title="No roadmap yet" text="Your roadmap is built from the missing skills in an analysis. Analyze a resume to create one." href="/analyze" cta="Analyze a resume" />;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <p className="text-sm text-muted">Based on your analysis for {a.job_title}{a.company ? ` at ${a.company}` : ""}.</p>
      <RoadmapList roadmap={a.roadmap} />
    </div>
  );
}

export default function RoadmapPage() {
  return (
    <AppShell title="Learning roadmap">
      <Suspense fallback={null}><Roadmap /></Suspense>
    </AppShell>
  );
}
