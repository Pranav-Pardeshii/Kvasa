import { motion } from "motion/react";
import { AlertCircle, BookOpen, Clock, RotateCcw } from "lucide-react";

import type { CuratedSource, DomainType } from "../api/sources-api";
import { getDomainPigmentClass } from "../utils/domain-styles";

interface CuratedFeedProps {
  articles: CuratedSource[];
  loading: boolean;
  error?: Error | null;
  onRetry?: () => void;
  onSelectArticle: (article: CuratedSource) => void;
  selectedDomain?: DomainType | "all";
  onDomainChange: (domain: DomainType | "all") => void;
}

const DOMAINS: Array<{ id: DomainType | "all"; label: string }> = [
  { id: "all", label: "All Domains" },
  { id: "tech", label: "Tech" },
  { id: "science", label: "Science" },
  { id: "psychology", label: "Psychology" },
  { id: "economics", label: "Economics" },
  { id: "philosophy", label: "Philosophy" },
];

function stripMarkdown(text: string): string {
  return text
    .replace(/^#+\s.*$/gm, "")
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    .replace(/[*_`#~>]/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

export function CuratedFeed({
  articles,
  loading,
  error = null,
  onRetry,
  onSelectArticle,
  selectedDomain = "all",
  onDomainChange,
}: CuratedFeedProps) {
  return (
    <div className="space-y-7">
      {/* Journal Header */}
      <header className="pb-4 border-b border-dashed border-[var(--border-hairline)] space-y-1">
        <h2 className="font-hand text-4xl font-bold text-[var(--ink-primary)] tracking-tight">
          Studies &amp; Curated Essays
        </h2>
        <p className="font-serif italic text-[15px] text-[var(--ink-secondary)]">
          Read slowly, close the page, and sketch the mechanism back in plain words.
        </p>
      </header>

      {/* Domain Filter Pills */}
      <div className="flex flex-wrap gap-2 items-center" role="group" aria-label="Domain filters">
        {DOMAINS.map((domain) => {
          const isActive = selectedDomain === domain.id;
          return (
            <button
              key={domain.id}
              type="button"
              onClick={() => onDomainChange(domain.id)}
              className={`ink-pill ${isActive ? "ink-pill-active" : ""}`}
            >
              {domain.label}
            </button>
          );
        })}
      </div>

      {loading && (
        <div className="sketch-box p-12 text-center text-[var(--ink-secondary)]">
          <p className="text-sm font-mono">Loading curated articles...</p>
        </div>
      )}

      {!loading && error && (
        <div
          role="alert"
          className="sketch-box p-8 flex flex-col items-center justify-center text-center gap-4 border-[var(--oil-sienna-border)] bg-[var(--oil-sienna-wash)]"
        >
          <div className="flex items-center gap-2 text-[var(--oil-sienna)] font-display text-lg font-bold">
            <AlertCircle className="w-5 h-5 shrink-0" />
            <span>Failed to load curated articles</span>
          </div>
          <p className="font-serif text-sm text-[var(--ink-secondary)] max-w-md">
            {error.message || "An unexpected error occurred while loading curated essays."}
          </p>
          {onRetry && (
            <button type="button" onClick={onRetry} className="btn-ink text-xs">
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Retry</span>
            </button>
          )}
        </div>
      )}

      {!loading && !error && articles.length === 0 && (
        <div className="sketch-box p-12 text-center text-[var(--ink-secondary)]">
          <p className="font-serif text-sm">No curated articles found for this domain.</p>
        </div>
      )}

      {/* Articles Grid: Alternating Sketchbook Plates */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {articles.map((article, idx) => {
          const wordCount = article.content_markdown.split(/\s+/).length;
          const readTimeMinutes = Math.max(1, Math.ceil(wordCount / 200));
          const pigmentClass = getDomainPigmentClass(article.domain);

          return (
            <motion.article
              key={article.id}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.2, delay: Math.min(idx * 0.03, 0.18) }}
              onClick={() => onSelectArticle(article)}
              className={`relative flex flex-col justify-between p-6 cursor-pointer group space-y-4 transition-transform duration-150 hover:-translate-y-0.5 before:content-[''] before:absolute before:inset-1.5 before:border before:border-[var(--border-faint)] before:rounded-[12px_3px_14px_4px] before:pointer-events-none ${
                idx % 2 === 0 ? "sketch-box" : "sketch-box-alt"
              }`}
            >
              <div className="space-y-3 relative z-10">
                <div className="flex items-center justify-between gap-2">
                  <span className={`pigment-tag lowercase ${pigmentClass}`}>{article.domain}</span>
                  <span className="flex items-center gap-1.5 text-xs text-[var(--ink-muted)] font-mono">
                    <Clock className="w-3.5 h-3.5" />
                    <span>{readTimeMinutes} min read</span>
                  </span>
                </div>

                <h3 className="font-display text-2xl font-bold text-[var(--ink-primary)] leading-snug">
                  {article.title}
                </h3>

                <p className="font-serif text-[15px] text-[var(--ink-secondary)] line-clamp-2 leading-relaxed">
                  {stripMarkdown(article.content_markdown).slice(0, 180)}
                  ...
                </p>
              </div>

              <div className="relative z-10 pt-3 border-t border-dashed border-[var(--border-hairline)] flex items-center justify-end">
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onSelectArticle(article);
                  }}
                  className="inline-flex items-center gap-1.5 font-serif text-sm font-semibold text-[var(--oil-primary)] group-hover:translate-x-0.5 transition-transform"
                >
                  <BookOpen className="w-4 h-4" />
                  <span>Read &amp; Teach</span>
                </button>
              </div>
            </motion.article>
          );
        })}
      </div>
    </div>
  );
}
