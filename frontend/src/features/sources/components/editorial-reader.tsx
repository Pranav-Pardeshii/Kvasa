import { useEffect, useState } from "react";
import { ArrowLeft, Clock, GraduationCap } from "lucide-react";
import type { CuratedSource, SourceDetail } from "../api/sources-api";
import { getDomainPigmentClass } from "../utils/domain-styles";

interface EditorialReaderProps {
  article: CuratedSource | SourceDetail;
  onBack: () => void;
  onStartTeaching?: (article: CuratedSource | SourceDetail) => void;
}

function renderInlineContent(text: string): React.ReactNode[] {
  const tokenRegex = /(\[[^\]]+\]\(https?:\/\/[^)\s]+\)|\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g;
  const parts = text.split(tokenRegex);

  return parts.map((part, index) => {
    const linkMatch = /^\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)$/.exec(part);
    if (linkMatch) {
      return (
        <a
          key={index}
          href={linkMatch[2]}
          target="_blank"
          rel="noreferrer"
          className="underline decoration-[var(--oil-primary)] underline-offset-4 text-[var(--oil-primary)] hover:opacity-80"
        >
          {linkMatch[1]}
        </a>
      );
    }
    if (part.startsWith("**") && part.endsWith("**") && part.length >= 4) {
      return (
        <strong key={index} className="font-semibold text-[var(--ink-primary)]">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("`") && part.endsWith("`") && part.length >= 2) {
      return (
        <code
          key={index}
          className="px-1.5 py-0.5 rounded font-mono text-xs bg-[var(--surface-well)] text-[var(--oil-primary)] border border-[var(--border-faint)]"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length >= 2) {
      return (
        <em key={index} className="italic">
          {part.slice(1, -1)}
        </em>
      );
    }
    return part;
  });
}

type MarkdownBlock =
  | { type: "code"; content: string }
  | { type: "blockquote"; content: string }
  | { type: "h2"; content: string }
  | { type: "h3"; content: string }
  | { type: "ul"; items: string[] }
  | { type: "ol"; items: string[] }
  | { type: "p"; content: string };

function parseMarkdownBlocks(markdown: string): MarkdownBlock[] {
  const blocks: MarkdownBlock[] = [];
  const lines = markdown.split("\n");
  let idx = 0;

  while (idx < lines.length) {
    const line = lines[idx];
    const trimmed = line.trim();

    if (!trimmed) {
      idx += 1;
      continue;
    }

    if (trimmed.startsWith("```")) {
      const codeLines: string[] = [];
      idx += 1;
      while (idx < lines.length && !lines[idx].trim().startsWith("```")) {
        codeLines.push(lines[idx]);
        idx += 1;
      }
      idx += 1;
      blocks.push({ type: "code", content: codeLines.join("\n") });
      continue;
    }

    if (trimmed.startsWith("# ")) {
      idx += 1;
      continue;
    }

    if (trimmed.startsWith("## ")) {
      blocks.push({ type: "h2", content: trimmed.replace(/^##\s+/, "") });
      idx += 1;
      continue;
    }

    if (trimmed.startsWith("### ")) {
      blocks.push({ type: "h3", content: trimmed.replace(/^###\s+/, "") });
      idx += 1;
      continue;
    }

    if (trimmed.startsWith(">")) {
      const quoteLines: string[] = [];
      while (idx < lines.length && lines[idx].trim().startsWith(">")) {
        quoteLines.push(lines[idx].trim().replace(/^>\s?/, ""));
        idx += 1;
      }
      blocks.push({ type: "blockquote", content: quoteLines.join(" ") });
      continue;
    }

    if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
      const items: string[] = [];
      while (
        idx < lines.length &&
        (lines[idx].trim().startsWith("- ") || lines[idx].trim().startsWith("* "))
      ) {
        items.push(lines[idx].trim().replace(/^[-*]\s+/, ""));
        idx += 1;
      }
      blocks.push({ type: "ul", items });
      continue;
    }

    if (/^\d+\.\s/.test(trimmed)) {
      const items: string[] = [];
      while (idx < lines.length && /^\d+\.\s/.test(lines[idx].trim())) {
        items.push(lines[idx].trim().replace(/^\d+\.\s+/, ""));
        idx += 1;
      }
      blocks.push({ type: "ol", items });
      continue;
    }

    const paraLines: string[] = [];
    while (idx < lines.length) {
      const current = lines[idx].trim();
      if (
        !current ||
        current.startsWith("```") ||
        current.startsWith("# ") ||
        current.startsWith("## ") ||
        current.startsWith("### ") ||
        current.startsWith(">") ||
        current.startsWith("- ") ||
        current.startsWith("* ") ||
        /^\d+\.\s/.test(current)
      ) {
        break;
      }
      paraLines.push(current);
      idx += 1;
    }
    if (paraLines.length > 0) {
      blocks.push({ type: "p", content: paraLines.join(" ") });
    }
  }

  return blocks;
}

export function EditorialReader({ article, onBack, onStartTeaching }: EditorialReaderProps) {
  const [scrollProgress, setScrollProgress] = useState(0);
  const wordsCount = article.content_markdown.split(/\s+/).filter(Boolean).length;
  const readMinutes = Math.max(1, Math.round(wordsCount / 200));
  const pigmentClass = getDomainPigmentClass(article.domain);

  useEffect(() => {
    const updateProgress = () => {
      const scrollTop = window.scrollY;
      const docHeight = document.documentElement.scrollHeight - window.innerHeight;
      if (docHeight <= 0) {
        setScrollProgress(0);
        return;
      }
      setScrollProgress(Math.min(100, Math.max(0, (scrollTop / docHeight) * 100)));
    };

    updateProgress();
    window.addEventListener("scroll", updateProgress, { passive: true });
    window.addEventListener("resize", updateProgress);
    return () => {
      window.removeEventListener("scroll", updateProgress);
      window.removeEventListener("resize", updateProgress);
    };
  }, [article.id]);

  const blocks = parseMarkdownBlocks(article.content_markdown);

  return (
    <>
      {/* Live Brushed Reading-Progress Bar fixed directly below TopNavBar */}
      <div
        className="fixed left-0 right-0 top-[62px] z-30 h-1 bg-[var(--surface-well)] pointer-events-none"
        aria-hidden="true"
      >
        <div
          className="h-full transition-[width] duration-75"
          style={{
            width: `${scrollProgress}%`,
            background: "linear-gradient(90deg, var(--oil-ochre) 0%, var(--oil-viridian) 100%)",
          }}
        />
      </div>

      {/* Diary Page Sheet */}
      <div className="sketch-box max-w-3xl mx-auto px-6 sm:px-12 py-8 sm:py-10">
        <div className="border-l border-[var(--border-faint)] pl-4 sm:pl-7 space-y-8">
          {/* Sheet Top Bar (no top Teach CTA) */}
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-dashed border-[var(--border-hairline)]">
            <button type="button" onClick={onBack} className="btn-ink text-xs">
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Back to Feed</span>
            </button>

            <div className="flex items-center gap-3">
              <span className={`pigment-tag lowercase ${pigmentClass}`}>{article.domain}</span>
              <span className="flex items-center gap-1 text-xs text-[var(--ink-muted)] font-mono">
                <Clock className="w-3.5 h-3.5" />
                <span>
                  {readMinutes} min read ({wordsCount} words)
                </span>
              </span>
            </div>
          </div>

          <article className="space-y-8">
            <header className="space-y-3 border-b border-dashed border-[var(--border-hairline)] pb-6">
              <h1 className="font-display text-3xl sm:text-4xl font-bold tracking-tight leading-tight text-[var(--ink-primary)]">
                {article.title}
              </h1>

              {article.url && (
                <p className="text-xs text-[var(--ink-muted)] truncate font-mono">
                  Source:{" "}
                  <a
                    href={article.url}
                    target="_blank"
                    rel="noreferrer"
                    className="underline hover:text-[var(--oil-primary)]"
                  >
                    {article.url}
                  </a>
                </p>
              )}
            </header>

            {/* Formatted Markdown Body */}
            <div className="space-y-5 font-serif text-[18px] leading-[1.82] text-[var(--ink-primary)]">
              {blocks.map((block, idx) => {
                switch (block.type) {
                  case "h2":
                    return (
                      <h2
                        key={idx}
                        className="font-serif text-2xl sm:text-[26px] font-bold text-[var(--oil-umber)] mt-8 mb-2 leading-tight"
                      >
                        {renderInlineContent(block.content)}
                      </h2>
                    );
                  case "h3":
                    return (
                      <h3
                        key={idx}
                        className="font-serif text-xl font-bold text-[var(--oil-umber)] mt-6 mb-1.5 leading-tight"
                      >
                        {renderInlineContent(block.content)}
                      </h3>
                    );
                  case "blockquote":
                    return (
                      <blockquote
                        key={idx}
                        className="font-hand text-[21px] leading-snug border-l-[3px] border-[var(--oil-ochre)] bg-[var(--oil-ochre-wash)] text-[var(--ink-primary)] px-4 py-3 rounded-r-xl"
                      >
                        {renderInlineContent(block.content)}
                      </blockquote>
                    );
                  case "code":
                    return (
                      <pre
                        key={idx}
                        className="p-4 rounded-xl bg-[var(--surface-well)] border border-[var(--border-hairline)] overflow-x-auto font-mono text-xs sm:text-sm leading-relaxed text-[var(--ink-primary)]"
                      >
                        <code>{block.content}</code>
                      </pre>
                    );
                  case "ul":
                    return (
                      <ul key={idx} className="list-disc list-inside space-y-2 pl-2">
                        {block.items.map((item, itemIdx) => (
                          <li key={itemIdx}>{renderInlineContent(item)}</li>
                        ))}
                      </ul>
                    );
                  case "ol":
                    return (
                      <ol key={idx} className="list-decimal list-inside space-y-2 pl-2">
                        {block.items.map((item, itemIdx) => (
                          <li key={itemIdx}>{renderInlineContent(item)}</li>
                        ))}
                      </ol>
                    );
                  case "p":
                  default:
                    return <p key={idx}>{renderInlineContent(block.content)}</p>;
                }
              })}
            </div>

            {/* Single Bottom Callout Plate */}
            <footer className="mt-10 p-6 rounded-2xl border-[1.5px] border-dashed border-[var(--oil-viridian-border)] bg-[var(--oil-viridian-wash)] flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 font-sans">
              <div className="space-y-1">
                <h2 className="font-serif text-lg sm:text-xl font-bold text-[var(--ink-primary)]">
                  Close the page &amp; explain it back
                </h2>
                <p className="font-serif text-sm text-[var(--ink-secondary)]">
                  Teach the Student AI in plain everyday words without looking back at your notes.
                </p>
              </div>
              <button
                type="button"
                onClick={() => onStartTeaching?.(article)}
                className="btn-brush shrink-0"
              >
                <GraduationCap className="w-4 h-4" />
                <span>Teach this Concept</span>
              </button>
            </footer>
          </article>
        </div>
      </div>
    </>
  );
}
