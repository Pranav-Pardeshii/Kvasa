import { BookOpen, Clock } from "lucide-react";

import type { CuratedSource, DomainType } from "../api/sources-api";

interface CuratedFeedProps {
  articles: CuratedSource[];
  loading: boolean;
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
    .replace(/[*_`#~]/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

export function CuratedFeed({
  articles,
  loading,
  onSelectArticle,
  selectedDomain = "all",
  onDomainChange,
}: CuratedFeedProps) {
  return (
    <div className="space-y-6">
      {/* Domain Filter Pills */}
      <div className="flex flex-wrap gap-2 items-center" role="group" aria-label="Domain filters">
        {DOMAINS.map((domain) => {
          const isActive = selectedDomain === domain.id;
          return (
            <button
              key={domain.id}
              type="button"
              onClick={() => onDomainChange(domain.id)}
              className={`rounded-full px-4 py-1.5 text-xs font-medium transition-all ${
                isActive
                  ? "bg-[#FAFAFA] text-[#09090B] font-semibold border border-transparent shadow-sm"
                  : "bg-[#121215] border border-[#27272A] text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#18181B]"
              }`}
            >
              {domain.label}
            </button>
          );
        })}
      </div>

      {loading && (
        <div className="p-12 text-center text-[#A1A1AA] bg-[#121215] rounded-2xl border border-[#27272A]">
          <p className="text-sm font-mono">Loading curated articles...</p>
        </div>
      )}

      {!loading && articles.length === 0 && (
        <div className="p-12 text-center text-[#A1A1AA] bg-[#121215] rounded-2xl border border-[#27272A]">
          <p className="text-sm">No curated articles found for this domain.</p>
        </div>
      )}

      {/* Articles Grid: Clean 2-column layout */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {articles.map((article) => {
          const wordCount = article.content_markdown.split(/\s+/).length;
          const readTimeMinutes = Math.max(1, Math.ceil(wordCount / 200));

          return (
            <article
              key={article.id}
              onClick={() => onSelectArticle(article)}
              className="flex flex-col justify-between p-6 bg-[#121215] border border-[#27272A] hover:border-[#10B981]/50 rounded-2xl shadow-lg transition-all duration-200 cursor-pointer group space-y-4"
            >
              <div className="space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="px-2.5 py-0.5 text-xs font-mono uppercase tracking-wider bg-[#18181B] text-[#10B981] border border-[#27272A] rounded-md font-medium">
                    {article.domain}
                  </span>
                  <span className="flex items-center gap-1.5 text-xs text-[#71717A] font-mono">
                    <Clock className="w-3.5 h-3.5" />
                    <span>{readTimeMinutes} min read</span>
                  </span>
                </div>

                <h3 className="text-lg font-semibold text-[#FAFAFA] leading-snug group-hover:text-white transition-colors font-sans">
                  {article.title}
                </h3>

                <p className="text-sm text-[#A1A1AA] line-clamp-2 leading-relaxed">
                  {stripMarkdown(article.content_markdown).slice(0, 180)}
                  ...
                </p>
              </div>

              <div className="pt-3 border-t border-[#18181B] flex items-center justify-end">
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onSelectArticle(article);
                  }}
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#10B981] group-hover:translate-x-0.5 transition-transform"
                >
                  <BookOpen className="w-3.5 h-3.5" />
                  <span>Read & Teach</span>
                </button>
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}
