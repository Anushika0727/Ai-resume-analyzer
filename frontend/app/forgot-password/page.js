"use client";
import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { CheckCircle2, KeyRound, Loader2 } from "lucide-react";
import Logo from "@/components/Logo";
import ErrorNotice from "@/components/ErrorNotice";
import { forgotPassword, resetPassword } from "@/lib/api";

function ForgotPasswordInner() {
  const params = useSearchParams();
  const initialToken = params.get("token") || "";

  const [email, setEmail] = useState("");
  const [token, setToken] = useState(initialToken);
  const [newPassword, setNewPassword] = useState("");
  const [step, setStep] = useState(initialToken ? "reset" : "request");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [done, setDone] = useState(false);

  async function requestReset(e) {
    e.preventDefault();
    setError("");
    setInfo("");
    setLoading(true);
    try {
      const res = await forgotPassword(email.trim());
      setInfo(res.message);
      if (res.dev_reset_token) {
        setToken(res.dev_reset_token);
        setInfo("Reset token generated for your local session. Enter your new password below.");
      }
      setStep("reset");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function submitReset(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await resetPassword({ token: token.trim(), new_password: newPassword });
      setInfo(res.message);
      setDone(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-brand-50 to-canvas px-4 py-12">
      <div className="mx-auto max-w-md space-y-6">
        <div className="flex justify-center">
          <Logo href="/" />
        </div>

        <div className="card p-6 sm:p-8">
          <h1 className="text-2xl font-bold text-ink">Reset your password</h1>
          <p className="mt-1 text-sm text-muted">
            {step === "request"
              ? "Enter your account email to generate a secure password reset link."
              : "Provide your reset token and choose a new password."}
          </p>

          {done ? (
            <div className="mt-6 space-y-4">
              <div className="flex items-start gap-2.5 rounded-xl bg-match-bg p-4 text-sm text-match-fg">
                <CheckCircle2 size={18} className="mt-0.5 shrink-0" aria-hidden />
                <span>{info}</span>
              </div>
              <Link href="/login" className="btn-primary w-full py-3">
                Go to sign in
              </Link>
            </div>
          ) : step === "request" ? (
            <form onSubmit={requestReset} className="mt-6 space-y-4">
              <div>
                <label htmlFor="email" className="mb-1.5 block text-sm font-semibold">Email address</label>
                <input
                  id="email"
                  type="email"
                  required
                  className="input"
                  placeholder="student@university.edu"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  disabled={loading}
                />
              </div>
              <ErrorNotice message={error} />
              <button type="submit" className="btn-primary w-full py-3" disabled={loading}>
                {loading ? <><Loader2 className="animate-spin" size={18} aria-hidden /> Sending…</> : "Request reset link"}
              </button>
              <button
                type="button"
                onClick={() => setStep("reset")}
                className="btn-ghost w-full"
              >
                I already have a reset token
              </button>
            </form>
          ) : (
            <form onSubmit={submitReset} className="mt-6 space-y-4">
              {info && <p className="rounded-xl bg-brand-50 p-3 text-xs text-brand-700">{info}</p>}
              <div>
                <label htmlFor="token" className="mb-1.5 block text-sm font-semibold">Reset token</label>
                <input
                  id="token"
                  type="text"
                  required
                  className="input"
                  placeholder="Paste reset token"
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  disabled={loading}
                />
              </div>
              <div>
                <label htmlFor="newPassword" className="mb-1.5 block text-sm font-semibold">New password</label>
                <input
                  id="newPassword"
                  type="password"
                  required
                  minLength={8}
                  className="input"
                  placeholder="At least 8 characters"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  disabled={loading}
                />
              </div>
              <ErrorNotice message={error} />
              <button type="submit" className="btn-primary w-full py-3" disabled={loading}>
                {loading ? <><Loader2 className="animate-spin" size={18} aria-hidden /> Updating…</> : <><KeyRound size={18} aria-hidden /> Set new password</>}
              </button>
            </form>
          )}

          <p className="mt-6 text-center text-sm text-muted">
            <Link href="/login" className="font-semibold text-brand-700 hover:underline">
              Back to sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}

export default function ForgotPasswordPage() {
  return (
    <Suspense fallback={null}>
      <ForgotPasswordInner />
    </Suspense>
  );
}
