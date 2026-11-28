"use client";
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Loader2, LogIn } from "lucide-react";
import Logo from "@/components/Logo";
import ErrorNotice from "@/components/ErrorNotice";
import { useAuth } from "@/components/AuthContext";

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const nextPath = params.get("next") || "/dashboard";
  const { user, login } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (user) router.replace(nextPath);
  }, [user, nextPath, router]);

  async function onSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login({ email: email.trim(), password });
      router.replace(nextPath);
    } catch (err) {
      setError(err.message);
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
          <h1 className="text-2xl font-bold text-ink">Sign in to your account</h1>
          <p className="mt-1 text-sm text-muted">Access your saved resumes, smart job matches, roadmaps, and tracker.</p>

          <form onSubmit={onSubmit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="email" className="mb-1.5 block text-sm font-semibold">Email address</label>
              <input
                id="email"
                type="email"
                required
                autoComplete="email"
                className="input"
                placeholder="student@university.edu"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                disabled={loading}
              />
            </div>

            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <label htmlFor="password" className="text-sm font-semibold">Password</label>
                <Link href="/forgot-password" className="text-xs font-semibold text-brand-700 hover:underline">
                  Forgot password?
                </Link>
              </div>
              <input
                id="password"
                type="password"
                required
                autoComplete="current-password"
                className="input"
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                disabled={loading}
              />
            </div>

            <ErrorNotice message={error} />

            <button type="submit" className="btn-primary w-full py-3" disabled={loading}>
              {loading ? <><Loader2 className="animate-spin" size={18} aria-hidden /> Signing in…</> : <><LogIn size={18} aria-hidden /> Sign in</>}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-muted">
            New to SkillScope?{" "}
            <Link href="/register" className="font-semibold text-brand-700 hover:underline">
              Create a student account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={null}>
      <LoginForm />
    </Suspense>
  );
}
