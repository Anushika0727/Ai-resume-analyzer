"use client";
import { useEffect, useState } from "react";
import { CheckCircle2, XCircle, Loader2, RefreshCw, KeyRound } from "lucide-react";
import AppShell from "@/components/AppShell";
import ErrorNotice from "@/components/ErrorNotice";
import { API_BASE, changePassword, getHealth, getJobProviders } from "@/lib/api";

export default function SettingsPage() {
  const [status, setStatus] = useState("checking");
  const [providers, setProviders] = useState([]);
  const [curPw, setCurPw] = useState("");
  const [newPw, setNewPw] = useState("");
  const [pwMsg, setPwMsg] = useState("");
  const [pwErr, setPwErr] = useState("");
  const [savingPw, setSavingPw] = useState(false);

  const check = () => {
    setStatus("checking");
    getHealth().then(() => setStatus("online")).catch(() => setStatus("offline"));
    getJobProviders().then(setProviders).catch(() => {});
  };

  useEffect(check, []);

  async function onChangePassword(e) {
    e.preventDefault();
    setPwErr("");
    setPwMsg("");
    setSavingPw(true);
    try {
      const res = await changePassword({ current_password: curPw, new_password: newPw });
      setPwMsg(res.message);
      setCurPw("");
      setNewPw("");
    } catch (err) {
      setPwErr(err.message);
    } finally {
      setSavingPw(false);
    }
  }

  return (
    <AppShell title="Settings">
      <div className="mx-auto max-w-3xl space-y-6">
        <section className="card p-6">
          <h2 className="text-lg font-bold">Backend Connection</h2>
          <dl className="mt-4 space-y-3 text-sm">
            <div className="flex justify-between gap-4">
              <dt className="text-muted">API Address</dt>
              <dd className="font-semibold">{API_BASE}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-muted">Status</dt>
              <dd className="flex items-center gap-1.5 font-semibold">
                {status === "checking" && <><Loader2 size={16} className="animate-spin" aria-hidden /> Checking…</>}
                {status === "online" && <><CheckCircle2 size={16} className="text-match-fg" aria-hidden /> Online</>}
                {status === "offline" && <><XCircle size={16} className="text-miss-fg" aria-hidden /> Not reachable</>}
              </dd>
            </div>
          </dl>
          <button onClick={check} className="btn-ghost mt-5">
            <RefreshCw size={16} aria-hidden /> Check again
          </button>
        </section>

        <section className="card p-6">
          <h2 className="text-lg font-bold">Configured Job Data Providers</h2>
          <p className="mt-1 text-xs text-muted">
            SkillScope fetches real job listings from legitimate APIs. Configure ADZUNA_APP_ID and ADZUNA_APP_KEY in backend environment variables to include Adzuna results.
          </p>
          <ul className="mt-4 divide-y divide-line text-sm">
            {providers.map((p) => (
              <li key={p.name} className="flex items-center justify-between py-2.5">
                <span className="font-semibold">{p.name}</span>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                    p.configured ? "bg-match-bg text-match-fg" : "bg-slate-100 text-muted"
                  }`}
                >
                  {p.configured ? "Enabled" : "Requires API Key"}
                </span>
              </li>
            ))}
          </ul>
        </section>

        <section className="card p-6">
          <h2 className="text-lg font-bold">Change Password</h2>
          <form onSubmit={onChangePassword} className="mt-4 space-y-4">
            <div>
              <label className="mb-1 block text-sm font-semibold">Current Password</label>
              <input type="password" required className="input" value={curPw} onChange={(e) => setCurPw(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-sm font-semibold">New Password (min 8 chars)</label>
              <input type="password" required minLength={8} className="input" value={newPw} onChange={(e) => setNewPw(e.target.value)} />
            </div>
            <ErrorNotice message={pwErr} />
            {pwMsg && <p className="rounded-xl bg-match-bg p-3 text-sm font-medium text-match-fg">{pwMsg}</p>}
            <button type="submit" className="btn-primary" disabled={savingPw}>
              {savingPw ? <Loader2 size={16} className="animate-spin" /> : <KeyRound size={16} aria-hidden />} Update Password
            </button>
          </form>
        </section>
      </div>
    </AppShell>
  );
}
