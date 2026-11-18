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
    <div className="max-w-2xl mx-auto p-6 sm:p-8 bg-[#121215] border border-[#27272A] rounded-2xl shadow-xl space-y-6">
      <div className="space-y-1">
        <h2 className="font-sans text-xl font-bold text-[#FAFAFA] tracking-tight flex items-center gap-2.5">
          <Terminal className="w-5 h-5 text-[#10B981]" />
          <span>Ingest Source for Teaching</span>
        </h2>
        <p className="text-xs text-[#A1A1AA]">
          Sources are extracted and paired with a hidden Ground-Truth Rubric for post-session judge
          evaluation.
        </p>
      </div>

      {/* Mode Switcher */}
      <div className="flex border border-[#27272A] rounded-xl p-1 bg-[#18181B]" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={mode === "url"}
          onClick={() => {
            setMode("url");
            setClientError(null);
          }}
          className={`flex-1 flex items-center justify-center gap-2 py-2 px-3 text-xs font-semibold rounded-lg transition-all ${
            mode === "url"
              ? "bg-[#10B981] text-[#09090B] shadow-sm"
              : "text-[#A1A1AA] hover:text-[#FAFAFA]"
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
          className={`flex-1 flex items-center justify-center gap-2 py-2 px-3 text-xs font-semibold rounded-lg transition-all ${
            mode === "markdown"
              ? "bg-[#10B981] text-[#09090B] shadow-sm"
              : "text-[#A1A1AA] hover:text-[#FAFAFA]"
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
              <label
                htmlFor="source-url"
                className="block font-sans text-xs font-medium text-[#A1A1AA] mb-1.5"
              >
                Article URL
              </label>
              <input
                id="source-url"
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://example.com/deep-dive-article"
                className="w-full px-3.5 py-2.5 text-sm bg-[#18181B] border border-[#27272A] text-[#FAFAFA] placeholder-[#71717A] rounded-xl focus:outline-none focus:border-[#10B981] focus:ring-1 focus:ring-[#10B981] transition-colors"
                disabled={busy}
              />
              <p className="mt-1 text-[11px] text-[#71717A]">
                Processed via Jina Reader to strip HTML and extract clean markdown.
              </p>
            </div>

            <div>
              <label
                htmlFor="source-url-title"
                className="block font-sans text-xs font-medium text-[#A1A1AA] mb-1.5"
              >
                Optional Title Override
              </label>
              <input
                id="source-url-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Leave blank to use extracted title"
                className="w-full px-3.5 py-2 text-sm bg-[#18181B] border border-[#27272A] text-[#FAFAFA] placeholder-[#71717A] rounded-xl focus:outline-none focus:border-[#10B981] focus:ring-1 focus:ring-[#10B981] transition-colors"
                disabled={busy}
              />
            </div>
          </>
        ) : (
          <>
            <div>
              <label
                htmlFor="source-title"
                className="block font-sans text-xs font-medium text-[#A1A1AA] mb-1.5"
              >
                Article Title
              </label>
              <input
                id="source-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="E.g., Quantum Computing Fundamentals"
                className="w-full px-3.5 py-2.5 text-sm bg-[#18181B] border border-[#27272A] text-[#FAFAFA] placeholder-[#71717A] rounded-xl focus:outline-none focus:border-[#10B981] focus:ring-1 focus:ring-[#10B981] transition-colors"
                disabled={busy}
              />
            </div>

            <div>
              <label
                htmlFor="source-content"
                className="block font-sans text-xs font-medium text-[#A1A1AA] mb-1.5"
              >
                Content Markdown ({contentMarkdown.length} characters)
              </label>
              <textarea
                id="source-content"
                rows={8}
                value={contentMarkdown}
                onChange={(e) => setContentMarkdown(e.target.value)}
                placeholder="# Introduction&#10;&#10;Paste full markdown here..."
                className="w-full px-3.5 py-2.5 text-sm font-mono bg-[#18181B] border border-[#27272A] text-[#FAFAFA] placeholder-[#71717A] rounded-xl focus:outline-none focus:border-[#10B981] focus:ring-1 focus:ring-[#10B981] transition-colors"
                disabled={busy}
              />
            </div>
          </>
        )}

        <div>
          <label
            htmlFor="source-domain"
            className="block font-sans text-xs font-medium text-[#A1A1AA] mb-1.5"
          >
            Domain Category
          </label>
          <select
            id="source-domain"
            value={domain}
            onChange={(e) => setDomain(e.target.value as DomainType)}
            className="w-full px-3.5 py-2 text-sm bg-[#18181B] border border-[#27272A] text-[#FAFAFA] rounded-xl focus:outline-none focus:border-[#10B981] focus:ring-1 focus:ring-[#10B981] transition-colors"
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
            className="p-3 text-xs text-rose-300 bg-rose-950/40 border border-rose-800 rounded-xl flex items-start gap-2"
          >
            <AlertCircle className="w-4 h-4 shrink-0 text-rose-400 mt-0.5" />
            <span>{displayedError}</span>
          </div>
        )}

        <button
          type="submit"
          disabled={busy}
          className="w-full flex items-center justify-center gap-2 py-2.5 px-4 text-sm font-semibold bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl transition-all disabled:opacity-60 disabled:cursor-not-allowed shadow-sm active:scale-[0.98]"
        >
          {busy ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>Extracting Rubric & Ingesting...</span>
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
