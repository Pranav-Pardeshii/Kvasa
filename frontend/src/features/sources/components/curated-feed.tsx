import { useState } from "react";
import { BookOpen, Clock, Sparkles } from "lucide-react";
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

export function CuratedFeed({
  articles,
  loading,
  onSelectArticle,
  selectedDomain = "all",
  onDomainChange,
}: CuratedFeedProps) {
  const [hoveredId, setHoveredId] = useState<string | null>(null);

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
              className={`px-3.5 py-1.5 text-xs font-medium rounded-full transition-all duration-150 border ${
                isActive
                  ? "bg-blue-600 border-blue-500 text-white shadow-sm"
                  : "bg-slate-900 border-slate-800 text-slate-300 hover:bg-slate-800 hover:text-white"
              }`}
            >
              {domain.label}
            </button>
          );
        })}
      </div>

      {loading && (
        <div className="p-12 text-center text-slate-400 bg-slate-900/50 rounded-xl border border-slate-800">
          <p className="text-sm">Loading curated articles...</p>
        </div>
      )}

      {!loading && articles.length === 0 && (
        <div className="p-12 text-center text-slate-400 bg-slate-900/50 rounded-xl border border-slate-800">
          <p className="text-sm">No curated articles found for this domain.</p>
        </div>
      )}

      {/* Articles Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {articles.map((article) => (
          <article
            key={article.id}
            onMouseEnter={() => setHoveredId(article.id)}
            onMouseLeave={() => setHoveredId(null)}
            className="flex flex-col justify-between p-5 bg-[#111827] border border-slate-800 rounded-xl shadow-lg transition-all duration-200 hover:border-slate-700 hover:shadow-blue-950/20"
          >
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="px-2.5 py-0.5 text-[11px] font-mono uppercase tracking-wider bg-slate-800 text-blue-400 border border-slate-700 rounded-md">
                  {article.domain}
                </span>
                <span className="flex items-center gap-1 text-xs text-slate-400">
                  <Clock className="w-3.5 h-3.5" />
                  <span>~5 min read</span>
                </span>
              </div>

              <h3 className="text-lg font-semibold text-white tracking-tight leading-snug">
                {article.title}
              </h3>

              <p className="text-xs text-slate-400 line-clamp-3 leading-relaxed">
                {article.content_markdown
                  .replace(/^#+\s.*$/gm, "")
                  .trim()
                  .slice(0, 200)}
                ...
              </p>
            </div>

            <div className="pt-4 mt-4 border-t border-slate-800 flex items-center justify-between">
              <span className="text-[11px] text-slate-400">Hidden Rubric Ready</span>
              <button
                type="button"
                onClick={() => onSelectArticle(article)}
                className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-blue-600 hover:bg-blue-500 text-white rounded-lg transition-colors"
              >
                <BookOpen className="w-3.5 h-3.5" />
                <span>Read & Teach</span>
                {hoveredId === article.id && (
                  <Sparkles className="w-3 h-3 text-amber-300 animate-pulse" />
                )}
              </button>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
