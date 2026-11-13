import { useState, type FormEvent } from "react";
import { AlertCircle, CheckCircle2, GraduationCap, Lock, Mail } from "lucide-react";

import { useAuth } from "./auth-provider";

export function AuthPanel() {
  const { signIn, signUp } = useAuth();
  const [mode, setMode] = useState<"sign-in" | "sign-up">("sign-in");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setMessage(null);

    try {
      if (mode === "sign-in") {
        await signIn(email.trim(), password);
      } else {
        const signedIn = await signUp(email.trim(), password);
        if (!signedIn) {
          setMessage("Check your email for a confirmation link, then sign in.");
        }
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Authentication failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section
      className="w-full max-w-md bg-[#111827] border border-[#374151] rounded-2xl p-8 shadow-2xl space-y-6"
      aria-labelledby="auth-title"
    >
      <div className="space-y-2">
        <div className="flex items-center gap-2">
          <GraduationCap className="w-5 h-5 text-[#3B82F6]" />
          <span className="font-mono text-xs uppercase tracking-widest text-[#9CA3AF]">
            COGNITIVE STUDIO ACCESS
          </span>
        </div>
        <h1 id="auth-title" className="font-serif text-3xl font-bold text-[#F9FAFB] tracking-tight">
          {mode === "sign-in" ? "Welcome to Kvasa" : "Create Account"}
        </h1>
        <p className="text-sm text-[#9CA3AF] leading-relaxed">
          Learn by teaching. Master concepts through Feynman dialogue and knowledge synthesis.
        </p>
      </div>

      <form className="space-y-4" onSubmit={handleSubmit}>
        <div className="space-y-1.5">
          <label className="flex items-center gap-2 text-xs font-mono uppercase tracking-wider text-[#9CA3AF]">
            <Mail className="w-3.5 h-3.5" />
            <span>Email</span>
          </label>
          <input
            className="w-full bg-[#0B0F17] border border-[#374151] rounded-lg px-3.5 py-2.5 text-[#F9FAFB] text-sm placeholder:text-[#9CA3AF] focus:outline-none focus:ring-2 focus:ring-[#3B82F6] focus:border-transparent transition-all"
            autoComplete="email"
            type="email"
            placeholder="you@domain.com"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </div>

        <div className="space-y-1.5">
          <label className="flex items-center gap-2 text-xs font-mono uppercase tracking-wider text-[#9CA3AF]">
            <Lock className="w-3.5 h-3.5" />
            <span>Password</span>
          </label>
          <input
            className="w-full bg-[#0B0F17] border border-[#374151] rounded-lg px-3.5 py-2.5 text-[#F9FAFB] text-sm placeholder:text-[#9CA3AF] focus:outline-none focus:ring-2 focus:ring-[#3B82F6] focus:border-transparent transition-all"
            autoComplete={mode === "sign-in" ? "current-password" : "new-password"}
            type="password"
            placeholder="••••••••"
            minLength={8}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
        </div>

        {error && (
          <div
            className="flex items-center gap-2 p-3 bg-[#F43F5E]/10 border border-[#F43F5E]/30 rounded-lg text-[#F43F5E] text-xs"
            role="alert"
          >
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {message && (
          <div
            className="flex items-center gap-2 p-3 bg-[#10B981]/10 border border-[#10B981]/30 rounded-lg text-[#10B981] text-xs"
            role="status"
          >
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{message}</span>
          </div>
        )}

        <button
          className="w-full bg-[#3B82F6] hover:bg-[#2563EB] active:scale-[0.98] text-white font-semibold py-2.5 rounded-lg transition-all text-sm shadow-md"
          type="submit"
          disabled={busy}
        >
          {busy ? "Processing…" : mode === "sign-in" ? "Sign in to Studio" : "Create Account"}
        </button>
      </form>

      <div className="text-center pt-2 border-t border-[#1F2937]">
        <button
          className="text-xs text-[#9CA3AF] hover:text-[#F9FAFB] transition-colors"
          type="button"
          onClick={() => {
            setMode(mode === "sign-in" ? "sign-up" : "sign-in");
            setError(null);
            setMessage(null);
          }}
        >
          {mode === "sign-in" ? "Need an account? Sign up" : "Already registered? Sign in"}
        </button>
      </div>
    </section>
  );
}
