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
              className={`px-3.5 py-1.5 text-xs font-mono uppercase tracking-wider rounded-lg transition-all duration-150 border ${
                isActive
                  ? "bg-[#3B82F6] border-[#3B82F6] text-white shadow-sm"
                  : "bg-[#111827] border-[#374151] text-[#9CA3AF] hover:bg-[#1F2937] hover:text-[#F9FAFB]"
              }`}
            >
              {domain.label}
            </button>
          );
        })}
      </div>

      {loading && (
        <div className="p-12 text-center text-[#9CA3AF] bg-[#111827] rounded-xl border border-[#374151]">
          <p className="text-sm font-mono">Loading curated articles...</p>
        </div>
      )}

      {!loading && articles.length === 0 && (
        <div className="p-12 text-center text-[#9CA3AF] bg-[#111827] rounded-xl border border-[#374151]">
          <p className="text-sm">No curated articles found for this domain.</p>
        </div>
      )}

      {/* Articles Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {articles.map((article, index) => {
          const paddedIndex = String(index + 1).padStart(2, "0");
          const wordCount = article.content_markdown.split(/\s+/).length;
          const readTimeMinutes = Math.max(1, Math.ceil(wordCount / 200));

          return (
            <article
              key={article.id}
              onClick={() => onSelectArticle(article)}
              className="flex flex-col justify-between p-6 bg-[#111827] border border-[#374151] hover:border-[#3B82F6]/60 rounded-xl shadow-lg transition-all duration-200 cursor-pointer group"
            >
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs uppercase tracking-wider text-[#9CA3AF] group-hover:text-[#3B82F6] transition-colors">
                    <span>{paddedIndex} // </span>
                    <span>{article.domain}</span>
                  </span>
                  <span className="flex items-center gap-1 text-xs text-[#9CA3AF]">
                    <Clock className="w-3.5 h-3.5" />
                    <span>~{readTimeMinutes} min</span>
                  </span>
                </div>

                <h3 className="font-serif text-xl font-bold text-[#F9FAFB] tracking-tight leading-snug group-hover:text-white transition-colors">
                  {article.title}
                </h3>

                <p className="text-sm text-[#D1D5DB] line-clamp-3 leading-relaxed">
                  {article.content_markdown
                    .replace(/^#+\s.*$/gm, "")
                    .trim()
                    .slice(0, 180)}
                  ...
                </p>
              </div>

              <div className="pt-4 mt-4 border-t border-[#1F2937] flex items-center justify-between text-xs">
                <span className="text-[#9CA3AF] font-mono text-[11px]">Hidden Rubric Ready</span>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onSelectArticle(article);
                  }}
                  className="flex items-center gap-1.5 font-medium text-[#3B82F6] hover:underline"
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
