import React, { useState } from "react";
import { AlertCircle, FileText, Link2, Loader2, Terminal } from "lucide-react";
import type { DomainType, SourceIngestInput } from "../api/sources-api";

interface SourceIngestFormProps {
  onSubmit: (input: SourceIngestInput) => Promise<void>;
  busy?: boolean;
  error?: string | null;
}

const DOMAINS: Array<{ id: DomainType; label: string }> = [
  { id: "tech", label: "Technology" },
  { id: "science", label: "Science" },
  { id: "psychology", label: "Psychology" },
  { id: "economics", label: "Economics" },
  { id: "philosophy", label: "Philosophy" },
];

export function SourceIngestForm({ onSubmit, busy = false, error = null }: SourceIngestFormProps) {
  const [mode, setMode] = useState<"url" | "markdown">("url");
  const [url, setUrl] = useState("");
  const [title, setTitle] = useState("");
  const [domain, setDomain] = useState<DomainType>("tech");
  const [contentMarkdown, setContentMarkdown] = useState("");
  const [clientError, setClientError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setClientError(null);

    if (mode === "url") {
      if (!url.trim()) {
        setClientError("Please enter a valid article URL.");
        return;
      }
      try {
        new URL(url.trim());
      } catch {
        setClientError("Please enter a fully-qualified URL (e.g. https://example.com/article).");
        return;
      }

      try {
        await onSubmit({
          url: url.trim(),
          title: title.trim() || undefined,
          domain,
        });
      } catch {
        /* error state is displayed via error prop */
      }
    } else {
      if (!title.trim()) {
        setClientError("Please provide a title for this source.");
        return;
      }
      if (!contentMarkdown.trim() || contentMarkdown.trim().length < 50) {
        setClientError("Content markdown must be at least 50 characters long.");
        return;
      }

      try {
        await onSubmit({
          title: title.trim(),
          domain,
          content_markdown: contentMarkdown.trim(),
        });
      } catch {
        /* error state is displayed via error prop */
      }
    }
  };

  const displayedError = clientError || error;

  return (
    <div className="sketch-box max-w-2xl mx-auto p-6 sm:p-8 space-y-6 text-[var(--ink-primary)]">
      <div className="space-y-1 pr-6">
        <h2 className="font-serif text-2xl font-bold text-[var(--ink-primary)] tracking-tight flex items-center gap-2.5">
          <Terminal className="w-5 h-5 text-[var(--oil-primary)] shrink-0" />
          <span>Ingest Source for Teaching</span>
        </h2>
        <p className="font-serif text-xs sm:text-sm text-[var(--ink-secondary)]">
          Sources are extracted and paired with a hidden Ground-Truth Rubric for post-session judge
          evaluation.
        </p>
      </div>

      {/* Mode Switcher */}
      <div className="flex flex-wrap gap-2" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={mode === "url"}
          onClick={() => {
            setMode("url");
            setClientError(null);
          }}
          className={`flex-1 inline-flex items-center justify-center gap-1.5 sm:gap-2 px-3 sm:px-4 text-xs sm:text-sm whitespace-nowrap ink-pill ${
            mode === "url" ? "ink-pill-active" : ""
          }`}
        >
          <Link2 className="w-3.5 h-3.5 shrink-0" />
          <span>
            Public URL<span className="sr-only sm:not-sr-only"> (Jina Reader)</span>
          </span>
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={mode === "markdown"}
          onClick={() => {
            setMode("markdown");
            setClientError(null);
          }}
          className={`flex-1 inline-flex items-center justify-center gap-1.5 sm:gap-2 px-3 sm:px-4 text-xs sm:text-sm whitespace-nowrap ink-pill ${
            mode === "markdown" ? "ink-pill-active" : ""
          }`}
        >
          <FileText className="w-3.5 h-3.5 shrink-0" />
          <span>
            Raw Markdown<span className="sr-only sm:not-sr-only"> Fallback</span>
          </span>
        </button>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {mode === "url" ? (
          <>
            <div>
              <label
                htmlFor="source-url"
                className="block font-sans text-xs font-medium text-[var(--ink-secondary)] mb-1.5"
              >
                Article URL
              </label>
              <input
                id="source-url"
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://example.com/deep-dive-article"
                className="sketch-input"
                disabled={busy}
              />
              <p className="mt-1 text-[11px] text-[var(--ink-muted)]">
                Processed via Jina Reader to strip HTML and extract clean markdown.
              </p>
            </div>

            <div>
              <label
                htmlFor="source-url-title"
                className="block font-sans text-xs font-medium text-[var(--ink-secondary)] mb-1.5"
              >
                Optional Title Override
              </label>
              <input
                id="source-url-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Leave blank to use extracted title"
                className="sketch-input"
                disabled={busy}
              />
            </div>
          </>
        ) : (
          <>
            <div>
              <label
                htmlFor="source-title"
                className="block font-sans text-xs font-medium text-[var(--ink-secondary)] mb-1.5"
              >
                Article Title
              </label>
              <input
                id="source-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="E.g., Quantum Computing Fundamentals"
                className="sketch-input"
                disabled={busy}
              />
            </div>

            <div>
              <label
                htmlFor="source-content"
                className="block font-sans text-xs font-medium text-[var(--ink-secondary)] mb-1.5"
              >
                Content Markdown ({contentMarkdown.length} characters)
              </label>
              <textarea
                id="source-content"
                rows={8}
                value={contentMarkdown}
                onChange={(e) => setContentMarkdown(e.target.value)}
                placeholder="# Introduction&#10;&#10;Paste full markdown here..."
                className="sketch-input font-mono text-xs sm:text-sm"
                disabled={busy}
              />
            </div>
          </>
        )}

        <div>
          <label
            htmlFor="source-domain"
            className="block font-sans text-xs font-medium text-[var(--ink-secondary)] mb-1.5"
          >
            Domain Category
          </label>
          <select
            id="source-domain"
            value={domain}
            onChange={(e) => setDomain(e.target.value as DomainType)}
            className="sketch-input font-sans text-sm"
            disabled={busy}
          >
            {DOMAINS.map((d) => (
              <option key={d.id} value={d.id}>
                {d.label}
              </option>
            ))}
          </select>
        </div>

        {displayedError && (
          <div
            role="alert"
            className="p-3 text-xs text-[var(--oil-sienna)] bg-[var(--oil-sienna-wash)] border border-[var(--oil-sienna-border)] rounded-xl flex items-start gap-2"
          >
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{displayedError}</span>
          </div>
        )}

        <button type="submit" disabled={busy} className="w-full btn-brush py-2.5">
          {busy ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>Extracting Rubric &amp; Ingesting...</span>
            </>
          ) : (
            <>
              <Terminal className="w-4 h-4" />
              <span>Ingest Source</span>
            </>
          )}
        </button>
      </form>
    </div>
  );
}
