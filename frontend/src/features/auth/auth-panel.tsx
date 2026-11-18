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
      className="w-full max-w-md bg-[#121215] border border-[#27272A] rounded-2xl p-8 shadow-2xl space-y-6 font-sans"
      aria-labelledby="auth-title"
    >
      <div className="space-y-2">
        <div className="flex items-center gap-2">
          <GraduationCap className="w-5 h-5 text-[#10B981]" />
          <span className="text-xs font-semibold text-[#10B981]">Cognitive Studio Access</span>
        </div>
        <h1
          id="auth-title"
          className="font-sans text-2xl sm:text-3xl font-bold text-[#FAFAFA] tracking-tight"
        >
          {mode === "sign-in" ? "Welcome to Kvasa" : "Create Account"}
        </h1>
        <p className="text-sm text-[#A1A1AA] leading-relaxed">
          Learn by teaching. Master concepts through Feynman dialogue and knowledge synthesis.
        </p>
      </div>

      <form className="space-y-4" onSubmit={handleSubmit}>
        <div className="space-y-1.5">
          <label className="flex items-center gap-2 text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">
            <Mail className="w-3.5 h-3.5" />
            <span>Email</span>
          </label>
          <input
            className="w-full bg-[#18181B] border border-[#27272A] rounded-xl px-3.5 py-2.5 text-[#FAFAFA] text-sm placeholder:text-[#71717A] focus:outline-none focus:border-[#10B981] focus:ring-1 focus:ring-[#10B981] transition-all"
            autoComplete="email"
            type="email"
            placeholder="you@domain.com"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </div>

        <div className="space-y-1.5">
          <label className="flex items-center gap-2 text-xs font-mono uppercase tracking-wider text-[#A1A1AA]">
            <Lock className="w-3.5 h-3.5" />
            <span>Password</span>
          </label>
          <input
            className="w-full bg-[#18181B] border border-[#27272A] rounded-xl px-3.5 py-2.5 text-[#FAFAFA] text-sm placeholder:text-[#71717A] focus:outline-none focus:border-[#10B981] focus:ring-1 focus:ring-[#10B981] transition-all"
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
            className="flex items-center gap-2 p-3 bg-rose-950/40 border border-rose-800 rounded-xl text-rose-300 text-xs"
            role="alert"
          >
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {message && (
          <div
            className="flex items-center gap-2 p-3 bg-[#10B981]/15 border border-[#10B981]/40 rounded-xl text-[#10B981] text-xs"
            role="status"
          >
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{message}</span>
          </div>
        )}

        <button
          className="w-full bg-[#10B981] hover:bg-[#059669] active:scale-[0.98] text-[#09090B] font-semibold py-2.5 rounded-xl transition-all text-sm shadow-md"
          type="submit"
          disabled={busy}
        >
          {busy ? "Processing…" : mode === "sign-in" ? "Sign in to Studio" : "Create Account"}
        </button>
      </form>

      <div className="text-center pt-2 border-t border-[#27272A]">
        <button
          className="text-xs text-[#A1A1AA] hover:text-[#FAFAFA] transition-colors"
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
