import { useState } from "react";
import {
  AlertCircle,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  Plus,
  RotateCcw,
  Trash2,
} from "lucide-react";
import type { Source, SourceList } from "../api/sources-api";
import { getDomainPigmentClass } from "../utils/domain-styles";

interface MySourcesProps {
  sourceList: SourceList | undefined;
  loading: boolean;
  error?: Error | null;
  onRetry?: () => void;
  onSelectSource: (source: Source) => void;
  onDeleteSource: (sourceId: string) => Promise<void>;
  onNavigateIngest: () => void;
  offset: number;
  onOffsetChange: (newOffset: number) => void;
  pageSize: number;
}

export function MySources({
  sourceList,
  loading,
  error = null,
  onRetry,
  onSelectSource,
  onDeleteSource,
  onNavigateIngest,
  offset,
  onOffsetChange,
  pageSize,
}: MySourcesProps) {
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const sources = sourceList?.items ?? [];
  const hasMore = sourceList?.pagination.has_more ?? false;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-dashed border-[var(--border-hairline)]">
        <div className="space-y-1">
          <h2 className="font-hand text-4xl font-bold text-[var(--ink-primary)] tracking-tight">
            Your Ingested Sources
          </h2>
          <p className="font-serif italic text-[15px] text-[var(--ink-secondary)]">
            Articles and texts you have imported for teaching sessions.
          </p>
        </div>
        <button type="button" onClick={onNavigateIngest} className="btn-brush">
          <Plus className="w-4 h-4" />
          <span>Ingest New</span>
        </button>
      </header>

      {loading && (
        <div className="sketch-box p-12 text-center text-[var(--ink-secondary)]">
          <p className="text-sm font-mono">Loading your sources...</p>
        </div>
      )}

      {!loading && error && (
        <div
          role="alert"
          className="sketch-box p-8 flex flex-col items-center justify-center text-center gap-4 border-[var(--oil-sienna-border)] bg-[var(--oil-sienna-wash)]"
        >
          <div className="flex items-center gap-2 text-[var(--oil-sienna)] font-display text-lg font-bold">
            <AlertCircle className="w-5 h-5 shrink-0" />
            <span>Failed to load your sources</span>
          </div>
          <p className="font-serif text-sm text-[var(--ink-secondary)] max-w-md">
            {error.message || "An unexpected error occurred while loading your library."}
          </p>
          {onRetry && (
            <button type="button" onClick={onRetry} className="btn-ink text-xs">
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Retry</span>
            </button>
          )}
        </div>
      )}

      {!loading && !error && sources.length === 0 && (
        <div className="sketch-box p-12 text-center space-y-4">
          <p className="font-display text-xl font-bold text-[var(--ink-primary)]">
            You haven&apos;t ingested any custom sources yet.
          </p>
          <p className="font-serif text-sm text-[var(--ink-secondary)] max-w-sm mx-auto">
            Import any public article URL or paste raw Markdown notes to start a new study session.
          </p>
          <button type="button" onClick={onNavigateIngest} className="btn-brush">
            <Plus className="w-4 h-4" />
            <span>Ingest Your First Source</span>
          </button>
        </div>
      )}

      {/* Source Cards List */}
      <div className="space-y-3.5">
        {sources.map((source, idx) => {
          const pigmentClass = getDomainPigmentClass(source.domain);

          return (
            <article
              key={source.id}
              className={`flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-5 transition-transform hover:-translate-y-0.5 ${
                idx % 2 === 0 ? "sketch-box" : "sketch-box-alt"
              }`}
            >
              <div className="space-y-1.5 min-w-0">
                <div className="flex items-center gap-2.5 flex-wrap">
                  <span className={`pigment-tag lowercase text-sm ${pigmentClass}`}>
                    {source.domain}
                  </span>
                  <h3 className="font-display text-xl font-bold text-[var(--ink-primary)] truncate max-w-md">
                    {source.title}
                  </h3>
                </div>
                <div className="flex items-center gap-3 text-xs text-[var(--ink-muted)] font-mono">
                  <span>Ingested {new Date(source.created_at).toLocaleDateString()}</span>
                  {source.url && (
                    <a
                      href={source.url}
                      target="_blank"
                      rel="noreferrer"
                      className="flex items-center gap-1 hover:text-[var(--oil-primary)] truncate max-w-xs transition-colors"
                    >
                      <ExternalLink className="w-3 h-3" />
                      <span className="truncate">{source.url}</span>
                    </a>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <button
                  type="button"
                  onClick={() => onSelectSource(source)}
                  className="btn-brush text-sm py-1.5 px-3.5"
                >
                  <BookOpen className="w-3.5 h-3.5" />
                  <span>Read &amp; Teach</span>
                </button>

                <button
                  type="button"
                  onClick={async () => {
                    if (deletingId === source.id) {
                      await onDeleteSource(source.id);
                      setDeletingId(null);
                    } else {
                      setDeletingId(source.id);
                    }
                  }}
                  className={`btn-ink text-sm py-1.5 px-3 ${
                    deletingId === source.id
                      ? "bg-[var(--oil-sienna-wash)] border-[var(--oil-sienna-border)] text-[var(--oil-sienna)]"
                      : "hover:text-[var(--oil-sienna)] hover:border-[var(--oil-sienna-border)]"
                  }`}
                  title={
                    deletingId === source.id ? "Click again to confirm delete" : "Delete source"
                  }
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>{deletingId === source.id ? "Confirm" : "Delete"}</span>
                </button>
              </div>
            </article>
          );
        })}
      </div>

      {/* Pagination */}
      {(offset > 0 || hasMore) && (
        <div className="flex items-center justify-between pt-4 border-t border-dashed border-[var(--border-hairline)] text-xs text-[var(--ink-secondary)]">
          <span className="font-mono">Showing {sources.length} sources</span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={offset === 0}
              onClick={() => onOffsetChange(Math.max(0, offset - pageSize))}
              className="btn-ink text-xs py-1.5 px-3 disabled:opacity-40"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
              <span>Previous</span>
            </button>
            <button
              type="button"
              disabled={!hasMore}
              onClick={() => onOffsetChange(offset + pageSize)}
              className="btn-ink text-xs py-1.5 px-3 disabled:opacity-40"
            >
              <span>Next</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
