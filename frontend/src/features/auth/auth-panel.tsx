import { useState, type FormEvent } from "react";
import { AlertCircle, CheckCircle2, Lock, Mail } from "lucide-react";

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
      className="w-full max-w-md sketch-box p-8 space-y-6 font-sans"
      aria-labelledby="auth-title"
    >
      <div className="space-y-1.5">
        <h2
          id="auth-title"
          className="font-display text-3xl font-semibold text-[var(--ink-primary)] tracking-tight"
        >
          {mode === "sign-in" ? "Welcome to Kvasa" : "Create Account"}
        </h2>
        <p className="font-serif text-sm text-[var(--ink-secondary)] leading-relaxed">
          Learn by teaching. Master concepts through Feynman dialogue and knowledge synthesis.
        </p>
      </div>

      <form className="space-y-4" onSubmit={handleSubmit}>
        <div className="space-y-1.5">
          <label
            htmlFor="auth-email"
            className="flex items-center gap-2 text-xs font-medium text-[var(--ink-secondary)]"
          >
            <Mail className="w-3.5 h-3.5" />
            <span>Email</span>
          </label>
          <input
            id="auth-email"
            className="w-full bg-[var(--surface-well)] border-[1.5px] border-[var(--border-hairline)] rounded-xl px-3.5 py-2.5 text-[var(--ink-primary)] text-sm placeholder:text-[var(--ink-muted)] focus:outline-none focus:border-[var(--oil-primary)] focus:ring-1 focus:ring-[var(--oil-primary)] transition-all"
            autoComplete="email"
            type="email"
            placeholder="you@domain.com"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </div>

        <div className="space-y-1.5">
          <label
            htmlFor="auth-password"
            className="flex items-center gap-2 text-xs font-medium text-[var(--ink-secondary)]"
          >
            <Lock className="w-3.5 h-3.5" />
            <span>Password</span>
          </label>
          <input
            id="auth-password"
            className="w-full bg-[var(--surface-well)] border-[1.5px] border-[var(--border-hairline)] rounded-xl px-3.5 py-2.5 text-[var(--ink-primary)] text-sm placeholder:text-[var(--ink-muted)] focus:outline-none focus:border-[var(--oil-primary)] focus:ring-1 focus:ring-[var(--oil-primary)] transition-all"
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
            className="flex items-center gap-2 p-3 bg-[var(--oil-sienna-wash)] border border-[var(--oil-sienna-border)] rounded-xl text-[var(--oil-sienna)] text-xs"
            role="alert"
          >
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {message && (
          <div
            className="flex items-center gap-2 p-3 bg-[var(--oil-viridian-wash)] border border-[var(--oil-viridian-border)] rounded-xl text-[var(--oil-viridian)] text-xs"
            role="status"
          >
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{message}</span>
          </div>
        )}

        <button
          className="w-full btn-brush font-semibold py-2.5 text-sm"
          type="submit"
          disabled={busy}
        >
          {busy ? "Processing…" : mode === "sign-in" ? "Sign in to Studio" : "Create Account"}
        </button>
      </form>

      <div className="text-center pt-3 border-t border-[var(--border-faint)]">
        <button
          className="text-xs text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] transition-colors"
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
