import React, { useState } from "react";
import { AlertCircle, FileText, Link2, Loader2, Sparkles } from "lucide-react";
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

      await onSubmit({
        url: url.trim(),
        title: title.trim() || undefined,
        domain,
      });
    } else {
      if (!title.trim()) {
        setClientError("Please provide a title for this source.");
        return;
      }
      if (!contentMarkdown.trim() || contentMarkdown.trim().length < 50) {
        setClientError("Content markdown must be at least 50 characters long.");
        return;
      }

      await onSubmit({
        title: title.trim(),
        domain,
        content_markdown: contentMarkdown.trim(),
      });
    }
  };

  const displayedError = clientError || error;

  return (
    <div className="max-w-2xl mx-auto p-6 bg-[#111827] border border-slate-800 rounded-xl shadow-xl space-y-6">
      <div className="space-y-1">
        <h2 className="text-xl font-semibold text-white tracking-tight flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-blue-400" />
          <span>Ingest Source for Teaching</span>
        </h2>
        <p className="text-xs text-slate-400">
          Sources are extracted and paired with a hidden Ground-Truth Rubric for post-session judge
          evaluation.
        </p>
      </div>

      {/* Mode Switcher */}
      <div className="flex border border-slate-800 rounded-lg p-1 bg-slate-900/60" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={mode === "url"}
          onClick={() => {
            setMode("url");
            setClientError(null);
          }}
          className={`flex-1 flex items-center justify-center gap-2 py-2 px-3 text-xs font-medium rounded-md transition-all ${
            mode === "url"
              ? "bg-blue-600 text-white shadow-sm"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          <Link2 className="w-3.5 h-3.5" />
          <span>Public URL (Jina Reader)</span>
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={mode === "markdown"}
          onClick={() => {
            setMode("markdown");
            setClientError(null);
          }}
          className={`flex-1 flex items-center justify-center gap-2 py-2 px-3 text-xs font-medium rounded-md transition-all ${
            mode === "markdown"
              ? "bg-blue-600 text-white shadow-sm"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          <FileText className="w-3.5 h-3.5" />
          <span>Raw Markdown Fallback</span>
        </button>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {mode === "url" ? (
          <>
            <div>
              <label htmlFor="source-url" className="block text-xs font-medium text-slate-300 mb-1">
                Article URL
              </label>
              <input
                id="source-url"
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://example.com/deep-dive-article"
                className="w-full px-3.5 py-2.5 text-sm bg-slate-900 border border-slate-700 text-white placeholder-slate-500 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                disabled={busy}
              />
              <p className="mt-1 text-[11px] text-slate-400">
                Processed via Jina Reader to strip HTML and extract clean markdown.
              </p>
            </div>

            <div>
              <label
                htmlFor="source-url-title"
                className="block text-xs font-medium text-slate-300 mb-1"
              >
                Optional Title Override
              </label>
              <input
                id="source-url-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Leave blank to use extracted title"
                className="w-full px-3.5 py-2 text-sm bg-slate-900 border border-slate-700 text-white placeholder-slate-500 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                disabled={busy}
              />
            </div>
          </>
        ) : (
          <>
            <div>
              <label
                htmlFor="source-title"
                className="block text-xs font-medium text-slate-300 mb-1"
              >
                Article Title
              </label>
              <input
                id="source-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="E.g., Quantum Computing Fundamentals"
                className="w-full px-3.5 py-2.5 text-sm bg-slate-900 border border-slate-700 text-white placeholder-slate-500 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                disabled={busy}
              />
            </div>

            <div>
              <label
                htmlFor="source-content"
                className="block text-xs font-medium text-slate-300 mb-1"
              >
                Content Markdown ({contentMarkdown.length} characters)
              </label>
              <textarea
                id="source-content"
                rows={8}
                value={contentMarkdown}
                onChange={(e) => setContentMarkdown(e.target.value)}
                placeholder="# Introduction&#10;&#10;Paste full markdown here..."
                className="w-full px-3.5 py-2.5 text-sm font-mono bg-slate-900 border border-slate-700 text-white placeholder-slate-500 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                disabled={busy}
              />
            </div>
          </>
        )}

        <div>
          <label htmlFor="source-domain" className="block text-xs font-medium text-slate-300 mb-1">
            Domain Category
          </label>
          <select
            id="source-domain"
            value={domain}
            onChange={(e) => setDomain(e.target.value as DomainType)}
            className="w-full px-3.5 py-2 text-sm bg-slate-900 border border-slate-700 text-white rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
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
            className="p-3 text-xs text-rose-300 bg-rose-950/30 border border-rose-800 rounded-lg flex items-start gap-2"
          >
            <AlertCircle className="w-4 h-4 shrink-0 text-rose-400 mt-0.5" />
            <span>{displayedError}</span>
          </div>
        )}

        <button
          type="submit"
          disabled={busy}
          className="w-full flex items-center justify-center gap-2 py-2.5 px-4 text-sm font-medium bg-blue-600 hover:bg-blue-500 text-white rounded-lg transition-colors disabled:opacity-60 disabled:cursor-not-allowed"
        >
          {busy ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>Extracting Rubric & Ingesting...</span>
            </>
          ) : (
            <>
              <Sparkles className="w-4 h-4" />
              <span>Ingest Source</span>
            </>
          )}
        </button>
      </form>
    </div>
  );
}
