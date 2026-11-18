import { useState } from "react";
import { ArrowLeft, Clock, GraduationCap, Moon, Sun } from "lucide-react";
import type { CuratedSource, SourceDetail } from "../api/sources-api";

interface EditorialReaderProps {
  article: CuratedSource | SourceDetail;
  onBack: () => void;
  onStartTeaching?: (article: CuratedSource | SourceDetail) => void;
}

export function EditorialReader({ article, onBack, onStartTeaching }: EditorialReaderProps) {
  const [surfaceTheme, setSurfaceTheme] = useState<"dark" | "light">("dark");
  const wordsCount = article.content_markdown.split(/\s+/).filter(Boolean).length;
  const readMinutes = Math.max(1, Math.round(wordsCount / 200));

  const isDark = surfaceTheme === "dark";

  return (
    <div
      className={`min-h-[85vh] rounded-2xl transition-colors duration-200 border ${
        isDark
          ? "bg-[#09090B] text-[#FAFAFA] border-[#27272A]"
          : "bg-[#FBFBFA] text-slate-800 border-slate-300"
      }`}
    >
      {/* Editorial Reader Toolbar */}
      <header
        className={`sticky top-0 z-10 px-6 py-4 flex items-center justify-between border-b backdrop-blur-md transition-colors ${
          isDark ? "bg-[#09090B]/90 border-[#27272A]" : "bg-[#FBFBFA]/90 border-slate-200/80"
        }`}
      >
        <button
          type="button"
          onClick={onBack}
          className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-xl border transition-colors ${
            isDark
              ? "bg-[#121215] border-[#27272A] text-[#A1A1AA] hover:bg-[#18181B] hover:text-[#FAFAFA]"
              : "bg-white border-slate-300 text-slate-700 hover:bg-slate-100"
          }`}
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Back to Feed</span>
        </button>

        <div className="flex items-center gap-3">
          {/* Surface Theme Toggle */}
          <button
            type="button"
            onClick={() => setSurfaceTheme(isDark ? "light" : "dark")}
            className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-xl border transition-colors ${
              isDark
                ? "bg-[#121215] border-[#27272A] text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#18181B]"
                : "bg-white border-slate-300 text-slate-700 hover:bg-slate-100"
            }`}
            aria-label={
              isDark ? "Switch to light parchment surface" : "Switch to dark obsidian surface"
            }
          >
            {isDark ? (
              <>
                <Sun className="w-3.5 h-3.5 text-amber-400" />
                <span>Parchment Surface</span>
              </>
            ) : (
              <>
                <Moon className="w-3.5 h-3.5 text-[#10B981]" />
                <span>Obsidian Surface</span>
              </>
            )}
          </button>

          {/* Teach this Concept CTA */}
          <button
            type="button"
            onClick={() => onStartTeaching?.(article)}
            className="flex items-center gap-1.5 px-4 py-1.5 text-xs font-semibold bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl shadow-md transition-colors active:scale-[0.98]"
          >
            <GraduationCap className="w-3.5 h-3.5" />
            <span>Teach this Concept</span>
          </button>
        </div>
      </header>

      {/* Article Container */}
      <article className="max-w-3xl mx-auto px-6 py-12 space-y-8 font-serif">
        <header className="space-y-4 border-b pb-6 border-[#27272A]/60">
          <div className="flex items-center gap-3 font-sans">
            <span
              className={`px-2.5 py-0.5 text-xs font-mono uppercase tracking-wider rounded-md border ${
                isDark
                  ? "bg-[#18181B] text-[#10B981] border-[#27272A]"
                  : "bg-emerald-50 text-emerald-700 border-emerald-200"
              }`}
            >
              {article.domain}
            </span>
            <span className="flex items-center gap-1 text-xs opacity-75 font-mono">
              <Clock className="w-3.5 h-3.5" />
              <span>
                {readMinutes} min read ({wordsCount} words)
              </span>
            </span>
          </div>

          <h1
            className={`text-3xl sm:text-4xl font-serif font-bold tracking-tight leading-tight ${
              isDark ? "text-white" : "text-slate-900"
            }`}
          >
            {article.title}
          </h1>

          {article.url && (
            <p className="text-xs opacity-60 truncate font-mono">
              Source:{" "}
              <a
                href={article.url}
                target="_blank"
                rel="noreferrer"
                className="underline hover:opacity-100"
              >
                {article.url}
              </a>
            </p>
          )}
        </header>

        {/* Formatted Markdown Body */}
        <div
          className={`prose max-w-none space-y-4 leading-relaxed text-base sm:text-lg ${isDark ? "text-[#E4E4E7]" : "text-slate-700"}`}
        >
          {article.content_markdown.split("\n\n").map((block, idx) => {
            const trimmed = block.trim();
            if (trimmed.startsWith("# ")) {
              return null; // Skip main title as it is already in the header
            }
            if (trimmed.startsWith("## ")) {
              return (
                <h2
                  key={idx}
                  className={`text-xl sm:text-2xl font-serif font-semibold mt-8 mb-3 ${
                    isDark ? "text-white" : "text-slate-900"
                  }`}
                >
                  {trimmed.replace(/^##\s+/, "")}
                </h2>
              );
            }
            if (trimmed.startsWith("### ")) {
              return (
                <h3
                  key={idx}
                  className={`text-lg sm:text-xl font-serif font-semibold mt-6 mb-2 ${
                    isDark ? "text-white" : "text-slate-900"
                  }`}
                >
                  {trimmed.replace(/^###\s+/, "")}
                </h3>
              );
            }
            if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
              const items = trimmed.split("\n").map((line) => line.replace(/^[-*]\s+/, ""));
              return (
                <ul key={idx} className="list-disc list-inside space-y-1.5 pl-2">
                  {items.map((item, itemIdx) => (
                    <li key={itemIdx}>{item}</li>
                  ))}
                </ul>
              );
            }
            return <p key={idx}>{trimmed}</p>;
          })}
        </div>

        {/* Bottom CTA */}
        <div className="pt-8 border-t border-[#27272A]/60 flex items-center justify-between font-sans">
          <button
            type="button"
            onClick={onBack}
            className="text-xs text-[#A1A1AA] hover:text-[#FAFAFA] transition-colors"
          >
            ← Return to workspace feed
          </button>
          <button
            type="button"
            onClick={() => onStartTeaching?.(article)}
            className="flex items-center gap-2 px-5 py-2.5 bg-[#10B981] hover:bg-[#059669] text-[#09090B] font-semibold text-xs rounded-xl shadow-lg transition-all active:scale-[0.98]"
          >
            <GraduationCap className="w-4 h-4" />
            <span>Teach this Concept</span>
          </button>
        </div>
      </article>
    </div>
  );
}
