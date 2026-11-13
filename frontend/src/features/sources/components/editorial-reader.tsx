import { useState } from "react";
import { ArrowLeft, BookOpen, Clock, GraduationCap, Moon, Sun } from "lucide-react";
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
          ? "bg-[#0E131F] text-slate-200 border-slate-800"
          : "bg-[#FBFBFA] text-slate-800 border-slate-300"
      }`}
    >
      {/* Editorial Reader Toolbar */}
      <header
        className={`sticky top-0 z-10 px-6 py-4 flex items-center justify-between border-b backdrop-blur-md transition-colors ${
          isDark ? "bg-[#0E131F]/90 border-slate-800/80" : "bg-[#FBFBFA]/90 border-slate-200/80"
        }`}
      >
        <button
          type="button"
          onClick={onBack}
          className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg border transition-colors ${
            isDark
              ? "bg-slate-900 border-slate-800 text-slate-300 hover:bg-slate-800 hover:text-white"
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
            className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg border transition-colors ${
              isDark
                ? "bg-slate-900 border-slate-800 text-slate-300 hover:bg-slate-800"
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
                <Moon className="w-3.5 h-3.5 text-blue-500" />
                <span>Obsidian Surface</span>
              </>
            )}
          </button>

          {/* Teach this Concept CTA */}
          <button
            type="button"
            onClick={() => onStartTeaching?.(article)}
            className="flex items-center gap-1.5 px-4 py-1.5 text-xs font-medium bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg shadow-md transition-colors"
          >
            <GraduationCap className="w-3.5 h-3.5" />
            <span>Teach this Concept</span>
          </button>
        </div>
      </header>

      {/* Article Container */}
      <article className="max-w-3xl mx-auto px-6 py-12 space-y-8">
        <header className="space-y-4 border-b pb-6 border-slate-800/40">
          <div className="flex items-center gap-3">
            <span
              className={`px-2.5 py-0.5 text-xs font-mono uppercase tracking-wider rounded-md border ${
                isDark
                  ? "bg-slate-900 text-blue-400 border-slate-800"
                  : "bg-blue-50 text-blue-700 border-blue-200"
              }`}
            >
              {article.domain}
            </span>
            <span className="flex items-center gap-1 text-xs opacity-75">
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
            <p className="text-xs opacity-60 truncate">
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
          className={`prose max-w-none space-y-4 leading-relaxed text-sm sm:text-base ${isDark ? "text-slate-300" : "text-slate-700"}`}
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
                  className={`text-lg font-serif font-medium mt-6 mb-2 ${
                    isDark ? "text-slate-100" : "text-slate-800"
                  }`}
                >
                  {trimmed.replace(/^###\s+/, "")}
                </h3>
              );
            }
            if (trimmed.startsWith("- ") || trimmed.startsWith("1. ")) {
              return (
                <div key={idx} className="pl-4 border-l-2 border-blue-500/30 my-3 space-y-1">
                  {trimmed.split("\n").map((li, liIdx) => (
                    <p key={liIdx} className="text-sm">
                      {li.replace(/^[-*]|\d+\.\s+/, "").trim()}
                    </p>
                  ))}
                </div>
              );
            }
            return (
              <p key={idx} className="leading-relaxed">
                {trimmed}
              </p>
            );
          })}
        </div>

        {/* Footer Teaching Callout */}
        <footer
          className={`p-6 rounded-xl border mt-12 flex flex-col sm:flex-row items-center justify-between gap-4 ${
            isDark ? "bg-slate-900/60 border-slate-800" : "bg-slate-100 border-slate-300"
          }`}
        >
          <div>
            <h4 className={`text-base font-semibold ${isDark ? "text-white" : "text-slate-900"}`}>
              Ready to test your comprehension?
            </h4>
            <p className="text-xs opacity-75 mt-0.5">
              Explain this concept to our epistemically isolated Student AI to earn mastery in your
              Knowledge Graph.
            </p>
          </div>
          <button
            type="button"
            onClick={() => onStartTeaching?.(article)}
            className="shrink-0 flex items-center gap-2 px-4 py-2 text-xs font-semibold bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg shadow transition-colors"
          >
            <GraduationCap className="w-3.5 h-3.5" />
            <span>Start Teaching Session</span>
          </button>
        </footer>

        {/* Sticky Bottom Floating Action Bar */}
        <div
          className={`sticky bottom-4 z-20 mx-auto max-w-2xl px-5 py-3 rounded-xl border backdrop-blur-md shadow-2xl flex items-center justify-between mt-8 ${
            isDark
              ? "bg-[#111827]/90 border-[#374151] text-[#9CA3AF]"
              : "bg-[#FFFFFF]/90 border-slate-300 text-slate-600"
          }`}
        >
          <div className="flex items-center gap-4 text-xs font-mono">
            <div className="flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-[#3B82F6]" />
              <span>{readMinutes} min read</span>
            </div>
            <div className="flex items-center gap-1.5">
              <BookOpen className="w-3.5 h-3.5" />
              <span className="uppercase">{article.domain}</span>
            </div>
          </div>
          <button
            type="button"
            onClick={() => onStartTeaching?.(article)}
            className="flex items-center gap-2 px-4 py-2 bg-[#3B82F6] hover:bg-[#2563EB] text-white text-xs font-semibold rounded-lg shadow transition-colors active:scale-[0.98]"
          >
            <GraduationCap className="w-4 h-4" />
            <span>Teach this Concept</span>
          </button>
        </div>
      </article>
    </div>
  );
}
