import { useState } from "react";
import { BookOpen, ChevronLeft, ChevronRight, ExternalLink, Plus, Trash2 } from "lucide-react";
import type { Source, SourceList } from "../api/sources-api";

interface MySourcesProps {
  sourceList: SourceList | undefined;
  loading: boolean;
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
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-serif text-xl font-bold text-[#F9FAFB] tracking-tight">
            Your Ingested Sources
          </h2>
          <p className="text-xs text-[#9CA3AF]">
            Articles and texts you have imported for teaching sessions.
          </p>
        </div>
        <button
          type="button"
          onClick={onNavigateIngest}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg transition-colors shadow-sm"
        >
          <Plus className="w-3.5 h-3.5" />
          <span>Ingest New</span>
        </button>
      </div>

      {loading && (
        <div className="p-12 text-center text-[#9CA3AF] bg-[#111827] rounded-xl border border-[#374151]">
          <p className="text-sm">Loading your sources...</p>
        </div>
      )}

      {!loading && sources.length === 0 && (
        <div className="p-12 text-center space-y-4 bg-[#111827] rounded-xl border border-[#374151]">
          <p className="text-sm text-[#D1D5DB]">You haven't ingested any custom sources yet.</p>
          <p className="text-xs text-[#9CA3AF] max-w-sm mx-auto">
            Import an article via Jina Reader or paste raw markdown to create a custom teaching
            session.
          </p>
          <button
            type="button"
            onClick={onNavigateIngest}
            className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg transition-colors shadow"
          >
            <Plus className="w-4 h-4" />
            <span>Ingest Your First Source</span>
          </button>
        </div>
      )}

      {/* Source Cards List */}
      <div className="space-y-3">
        {sources.map((source) => (
          <article
            key={source.id}
            className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-4 bg-[#111827] border border-[#374151] rounded-xl hover:border-[#4B5563] transition-colors"
          >
            <div className="space-y-1 min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <span className="px-2 py-0.5 text-[10px] font-mono uppercase tracking-wider bg-[#1F2937] text-[#3B82F6] border border-[#374151] rounded">
                  {source.domain}
                </span>
                <h3 className="font-serif text-base font-medium text-[#F9FAFB] truncate max-w-md">
                  {source.title}
                </h3>
              </div>
              <div className="flex items-center gap-3 text-xs text-[#9CA3AF]">
                <span>Ingested {new Date(source.created_at).toLocaleDateString()}</span>
                {source.url && (
                  <a
                    href={source.url}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-center gap-1 hover:text-[#3B82F6] truncate max-w-xs transition-colors"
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
                className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-lg transition-colors"
              >
                <BookOpen className="w-3.5 h-3.5" />
                <span>Read & Teach</span>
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
                className={`flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium rounded-lg border transition-colors ${
                  deletingId === source.id
                    ? "bg-rose-950/60 border-rose-800 text-rose-300 hover:bg-rose-900"
                    : "bg-[#0B0F17] border-[#374151] text-[#9CA3AF] hover:text-rose-400 hover:border-rose-900"
                }`}
                title={deletingId === source.id ? "Click again to confirm delete" : "Delete source"}
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>{deletingId === source.id ? "Confirm" : "Delete"}</span>
              </button>
            </div>
          </article>
        ))}
      </div>

      {/* Pagination */}
      {(offset > 0 || hasMore) && (
        <div className="flex items-center justify-between pt-4 border-t border-[#374151] text-xs text-[#9CA3AF]">
          <span className="font-mono">Showing {sources.length} sources</span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={offset === 0}
              onClick={() => onOffsetChange(Math.max(0, offset - pageSize))}
              className="flex items-center gap-1 px-3 py-1.5 bg-[#111827] border border-[#374151] rounded-md text-[#D1D5DB] disabled:opacity-40 disabled:cursor-not-allowed hover:bg-[#1F2937] hover:text-[#F9FAFB] transition-colors"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
              <span>Previous</span>
            </button>
            <button
              type="button"
              disabled={!hasMore}
              onClick={() => onOffsetChange(offset + pageSize)}
              className="flex items-center gap-1 px-3 py-1.5 bg-[#111827] border border-[#374151] rounded-md text-[#D1D5DB] disabled:opacity-40 disabled:cursor-not-allowed hover:bg-[#1F2937] hover:text-[#F9FAFB] transition-colors"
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
