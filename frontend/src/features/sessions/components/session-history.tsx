import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  Calendar,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Clock,
  GitMerge,
  HelpCircle,
  Loader2,
  ShieldAlert,
} from "lucide-react";

import { useAuth } from "../../auth/auth-provider";
import { listSessions, type TeachingSession } from "../api/sessions-api";

interface SessionHistoryProps {
  onSelectSession: (session: TeachingSession) => void;
  onBrowseFeed: () => void;
}

interface TopicSessionGroup {
  sourceId: string;
  primary: TeachingSession;
  older: TeachingSession[];
}

function groupSessionsByTopic(sessions: TeachingSession[]): TopicSessionGroup[] {
  const bySource = new Map<string, TeachingSession[]>();
  for (const session of sessions) {
    const bucket = bySource.get(session.source_id);
    if (bucket) {
      bucket.push(session);
    } else {
      bySource.set(session.source_id, [session]);
    }
  }

  const groups: TopicSessionGroup[] = [];
  for (const [sourceId, items] of bySource.entries()) {
    const sorted = [...items].sort(
      (a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime(),
    );
    const primary = sorted.find((s) => s.status === "active") ?? sorted[0];
    const older = sorted.filter((s) => s.id !== primary.id);
    groups.push({ sourceId, primary, older });
  }
  return groups;
}

function renderStatusPill(session: TeachingSession) {
  if (session.status !== "completed") {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 text-[11px] font-sans bg-[#18181B] border border-[#27272A] text-[#10B981] rounded-full">
        <HelpCircle className="w-3 h-3" />
        <span>In Progress</span>
      </span>
    );
  }
  switch (session.node_status) {
    case "synthesized":
      return (
        <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 text-[11px] font-sans bg-[#10B981]/15 border border-[#10B981]/40 text-[#10B981] rounded-full">
          <GitMerge className="w-3 h-3" />
          <span>Synthesized</span>
        </span>
      );
    case "grounded":
      return (
        <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 text-[11px] font-sans bg-[#10B981]/15 border border-[#10B981]/40 text-[#10B981] rounded-full">
          <CheckCircle2 className="w-3 h-3" />
          <span>Grounded</span>
        </span>
      );
    case "misaligned":
      return (
        <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 text-[11px] font-sans bg-[#F43F5E]/15 border border-[#F43F5E]/40 text-[#F43F5E] rounded-full">
          <ShieldAlert className="w-3 h-3" />
          <span>Misaligned</span>
        </span>
      );
    case "forming":
    default:
      return (
        <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 text-[11px] font-sans bg-[#F59E0B]/15 border border-[#F59E0B]/40 text-[#F59E0B] rounded-full">
          <Clock className="w-3 h-3" />
          <span>Forming</span>
        </span>
      );
  }
}

export function SessionHistory({ onSelectSession, onBrowseFeed }: SessionHistoryProps) {
  const { session: authSession } = useAuth();
  const token = authSession?.access_token ?? "";
  const [offset, setOffset] = useState(0);
  const [expandedTopics, setExpandedTopics] = useState<Record<string, boolean>>({});
  const pageSize = 100;

  const { data, isPending, error, refetch } = useQuery({
    queryKey: ["teaching_sessions", authSession?.user.id, offset],
    queryFn: () => listSessions(token, offset, pageSize),
    enabled: Boolean(token),
  });

  const sessions = useMemo(() => data?.items ?? [], [data?.items]);
  const topicGroups = useMemo(() => groupSessionsByTopic(sessions), [sessions]);
  const hasMore = data?.pagination.has_more ?? false;

  const formatDate = (isoString: string): string => {
    try {
      const d = new Date(isoString);
      return d.toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch {
      return isoString;
    }
  };

  if (isPending) {
    return (
      <div className="flex flex-col items-center justify-center p-16 space-y-4">
        <Loader2 className="w-8 h-8 text-[#10B981] animate-spin" />
        <span className="font-sans text-xs uppercase tracking-widest text-[#A1A1AA]">
          Loading Teaching History...
        </span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-6 bg-[#121215] border border-rose-900/60 rounded-2xl text-center space-y-3">
        <AlertCircle className="w-8 h-8 text-[#F43F5E] mx-auto" />
        <h3 className="font-sans text-lg font-bold text-[#FAFAFA]">
          Failed to Load Session History
        </h3>
        <p className="text-xs text-[#A1A1AA] max-w-md mx-auto">
          {error instanceof Error ? error.message : "An unexpected error occurred."}
        </p>
        <button
          type="button"
          onClick={() => void refetch()}
          className="px-4 py-2 bg-[#18181B] hover:bg-[#27272A] border border-[#27272A] text-[#FAFAFA] rounded-xl text-xs font-sans transition-colors"
        >
          Retry
        </button>
      </div>
    );
  }

  if (sessions.length === 0) {
    return (
      <div className="p-12 bg-[#121215] border border-[#27272A] rounded-2xl text-center space-y-4 max-w-xl mx-auto shadow-xl">
        <div className="w-12 h-12 rounded-2xl bg-[#18181B] border border-[#27272A] flex items-center justify-center mx-auto text-[#A1A1AA]">
          <Clock className="w-6 h-6" />
        </div>
        <div className="space-y-1">
          <h3 className="font-sans text-xl font-bold text-[#FAFAFA]">No Teaching Sessions Yet</h3>
          <p className="text-xs text-[#A1A1AA] leading-relaxed">
            Pick an article from the curated feed or ingest your own content to start teaching your
            inquisitive Student AI.
          </p>
        </div>
        <button
          type="button"
          onClick={onBrowseFeed}
          className="inline-flex items-center gap-2 px-5 py-2.5 bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl text-xs font-semibold shadow-lg transition-all active:scale-[0.98]"
        >
          <BookOpen className="w-4 h-4" />
          <span>Browse Curated Feed</span>
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 pb-2 border-b border-[#27272A]">
        <div>
          <h2 className="font-sans text-2xl font-bold text-[#FAFAFA] tracking-tight">
            Teaching Session History
          </h2>
          <p className="text-xs text-[#A1A1AA] mt-0.5">
            Review past Socratic dialogues, epistemic debriefs, and resume in-progress sessions.
          </p>
        </div>
        <div className="font-sans text-xs text-[#A1A1AA] bg-[#121215] border border-[#27272A] px-3 py-1.5 rounded-lg">
          <span className="font-mono">{topicGroups.length}</span> topic
          {topicGroups.length === 1 ? "" : "s"} (
          <span className="font-mono">{sessions.length}</span> session
          {sessions.length === 1 ? "" : "s"})
        </div>
      </header>

      <div className="grid gap-4" role="feed" aria-label="Teaching Sessions List">
        {topicGroups.map((group) => {
          const session = group.primary;
          const isCompleted = session.status === "completed";
          const isExpanded = Boolean(expandedTopics[group.sourceId]);

          return (
            <article
              key={session.id}
              className="p-5 bg-[#121215] border border-[#27272A] hover:border-[#3F3F46] rounded-2xl shadow-lg transition-all"
            >
              <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
                <div className="space-y-2 flex-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="px-2 py-0.5 text-[10px] font-sans uppercase tracking-wider bg-[#18181B] text-[#A1A1AA] border border-[#27272A] rounded">
                      {session.domain ?? "tech"}
                    </span>

                    {renderStatusPill(session)}

                    {(session.total_pillars ?? 0) > 0 && (
                      <span className="inline-flex items-center gap-1 text-[11px] text-[#A1A1AA] bg-[#18181B] border border-[#27272A] px-2 py-0.5 rounded">
                        <span className="font-mono text-[#FAFAFA]">
                          {session.covered_pillars_count ?? 0}/{session.total_pillars}
                        </span>{" "}
                        <span>Solid</span>
                      </span>
                    )}
                  </div>

                  <h3 className="font-sans text-lg font-bold text-[#FAFAFA] tracking-tight truncate">
                    {session.source_title && session.source_title.trim()
                      ? session.source_title
                      : `Teaching Session ${session.id.slice(0, 8)}`}
                  </h3>

                  <div className="flex items-center gap-2 text-xs font-mono text-[#71717A]">
                    <Calendar className="w-3.5 h-3.5" />
                    <span>{formatDate(session.created_at)}</span>
                  </div>
                </div>

                <div className="shrink-0 w-full md:w-auto">
                  {isCompleted ? (
                    <button
                      type="button"
                      onClick={() => onSelectSession(session)}
                      className="w-full md:w-auto flex items-center justify-center gap-2 px-5 py-2.5 bg-[#18181B] hover:bg-[#27272A] border border-[#27272A] hover:border-[#3F3F46] text-[#FAFAFA] rounded-xl text-xs font-semibold shadow transition-colors active:scale-[0.98]"
                    >
                      <span>View Debrief</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={() => onSelectSession(session)}
                      className="w-full md:w-auto flex items-center justify-center gap-2 px-5 py-2.5 bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl text-xs font-semibold shadow-md transition-colors active:scale-[0.98]"
                    >
                      <span>Resume Session</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </div>

              {group.older.length > 0 && (
                <div className="mt-4 pt-3 border-t border-[#27272A]/70">
                  <button
                    type="button"
                    aria-expanded={isExpanded}
                    onClick={() =>
                      setExpandedTopics((prev) => ({
                        ...prev,
                        [group.sourceId]: !prev[group.sourceId],
                      }))
                    }
                    className="inline-flex items-center gap-1.5 text-xs font-medium text-[#A1A1AA] hover:text-[#FAFAFA] transition-colors"
                  >
                    {isExpanded ? (
                      <ChevronDown className="w-3.5 h-3.5" />
                    ) : (
                      <ChevronRight className="w-3.5 h-3.5" />
                    )}
                    <span>
                      {group.older.length} earlier attempt{group.older.length === 1 ? "" : "s"}
                    </span>
                  </button>

                  {isExpanded && (
                    <ul className="mt-2.5 space-y-2">
                      {group.older.map((attempt) => {
                        const attemptCompleted = attempt.status === "completed";
                        return (
                          <li
                            key={attempt.id}
                            className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 bg-[#18181B] border border-[#27272A] rounded-xl text-xs"
                          >
                            <div className="flex flex-wrap items-center gap-2 min-w-0">
                              {renderStatusPill(attempt)}
                              {(attempt.total_pillars ?? 0) > 0 && (
                                <span className="font-mono text-[11px] text-[#A1A1AA]">
                                  {attempt.covered_pillars_count ?? 0}/{attempt.total_pillars} Solid
                                </span>
                              )}
                              <span className="font-mono text-[11px] text-[#71717A]">
                                {formatDate(attempt.created_at)}
                              </span>
                            </div>
                            <button
                              type="button"
                              onClick={() => onSelectSession(attempt)}
                              className="inline-flex items-center gap-1 px-2.5 py-1 bg-[#121215] hover:bg-[#27272A] border border-[#27272A] text-[#FAFAFA] rounded-lg text-[11px] font-medium transition-colors"
                            >
                              <span>{attemptCompleted ? "View Debrief" : "Resume"}</span>
                              <ArrowRight className="w-3 h-3" />
                            </button>
                          </li>
                        );
                      })}
                    </ul>
                  )}
                </div>
              )}
            </article>
          );
        })}
      </div>

      {/* Pagination Controls */}
      {(offset > 0 || hasMore) && (
        <div className="flex items-center justify-between pt-4 border-t border-[#27272A]">
          <button
            type="button"
            disabled={offset === 0}
            onClick={() => setOffset((prev) => Math.max(0, prev - pageSize))}
            className="px-4 py-2 text-xs font-sans font-medium bg-[#121215] border border-[#27272A] text-[#FAFAFA] hover:bg-[#18181B] disabled:opacity-40 disabled:cursor-not-allowed rounded-lg transition-colors"
          >
            Previous
          </button>
          <span className="text-xs font-sans text-[#71717A]">
            Page <span className="font-mono">{Math.floor(offset / pageSize) + 1}</span>
          </span>
          <button
            type="button"
            disabled={!hasMore}
            onClick={() => setOffset((prev) => prev + pageSize)}
            className="px-4 py-2 text-xs font-sans font-medium bg-[#121215] border border-[#27272A] text-[#FAFAFA] hover:bg-[#18181B] disabled:opacity-40 disabled:cursor-not-allowed rounded-lg transition-colors"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
