import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "motion/react";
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
import { getDomainPigmentClass } from "../../sources/utils/domain-styles";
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
      <span className="pigment-tag text-sm bg-[var(--oil-primary-wash)] text-[var(--oil-primary)]">
        <HelpCircle className="w-3 h-3" />
        <span>In Progress</span>
      </span>
    );
  }
  switch (session.node_status) {
    case "synthesized":
      return (
        <span className="pigment-tag text-sm bg-[var(--oil-viridian-wash)] text-[var(--oil-viridian)]">
          <GitMerge className="w-3 h-3" />
          <span>Synthesized</span>
        </span>
      );
    case "grounded":
      return (
        <span className="pigment-tag text-sm bg-[var(--oil-viridian-wash)] text-[var(--oil-viridian)]">
          <CheckCircle2 className="w-3 h-3" />
          <span>Grounded</span>
        </span>
      );
    case "misaligned":
      return (
        <span className="pigment-tag text-sm bg-[var(--oil-sienna-wash)] text-[var(--oil-sienna)]">
          <ShieldAlert className="w-3 h-3" />
          <span>Misaligned</span>
        </span>
      );
    case "forming":
    default:
      return (
        <span className="pigment-tag text-sm bg-[var(--oil-ochre-wash)] text-[var(--oil-ochre)]">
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
        <Loader2 className="w-8 h-8 text-[var(--oil-primary)] animate-spin" />
        <span className="font-serif text-sm text-[var(--ink-secondary)]">
          Loading Teaching History...
        </span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="sketch-box p-6 border-[var(--oil-sienna-border)] text-center space-y-3">
        <AlertCircle className="w-8 h-8 text-[var(--oil-sienna)] mx-auto" />
        <h3 className="font-display text-xl font-bold text-[var(--ink-primary)]">
          Failed to Load Session History
        </h3>
        <p className="font-serif text-sm text-[var(--ink-secondary)] max-w-md mx-auto">
          {error instanceof Error ? error.message : "An unexpected error occurred."}
        </p>
        <button type="button" onClick={() => void refetch()} className="btn-ink text-xs">
          Retry
        </button>
      </div>
    );
  }

  if (sessions.length === 0) {
    return (
      <div className="sketch-box p-12 text-center space-y-4 max-w-xl mx-auto">
        <div className="w-12 h-12 rounded-2xl bg-[var(--surface-well)] border border-[var(--border-hairline)] flex items-center justify-center mx-auto text-[var(--ink-secondary)]">
          <Clock className="w-6 h-6" />
        </div>
        <div className="space-y-1">
          <h3 className="font-display text-2xl font-bold text-[var(--ink-primary)]">
            No Teaching Sessions Yet
          </h3>
          <p className="font-serif text-sm text-[var(--ink-secondary)] leading-relaxed">
            Pick an article from the curated feed or ingest your own content to start teaching your
            inquisitive Student AI.
          </p>
        </div>
        <button type="button" onClick={onBrowseFeed} className="btn-brush">
          <BookOpen className="w-4 h-4" />
          <span>Browse Curated Feed</span>
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-dashed border-[var(--border-hairline)]">
        <div className="space-y-1">
          <h2 className="font-hand text-4xl font-bold text-[var(--ink-primary)] tracking-tight">
            Teaching Session History
          </h2>
          <p className="font-serif italic text-[15px] text-[var(--ink-secondary)]">
            Review past Socratic dialogues, epistemic debriefs, and resume in-progress sessions.
          </p>
        </div>
        <div className="sketch-box-alt font-sans text-xs text-[var(--ink-secondary)] px-3 py-1.5">
          <span className="font-mono font-semibold text-[var(--ink-primary)]">
            {topicGroups.length}
          </span>{" "}
          topic{topicGroups.length === 1 ? "" : "s"} (
          <span className="font-mono">{sessions.length}</span> session
          {sessions.length === 1 ? "" : "s"})
        </div>
      </header>

      <div className="grid gap-4" role="feed" aria-label="Teaching Sessions List">
        {topicGroups.map((group, idx) => {
          const session = group.primary;
          const isCompleted = session.status === "completed";
          const isExpanded = Boolean(expandedTopics[group.sourceId]);

          return (
            <article
              key={session.id}
              className={`min-w-0 p-5 transition-transform hover:-translate-y-0.5 ${
                idx % 2 === 0 ? "sketch-box" : "sketch-box-alt"
              }`}
            >
              <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
                <div className="space-y-2 flex-1 min-w-0 w-full">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`pigment-tag lowercase ${getDomainPigmentClass(session.domain)}`}
                    >
                      {session.domain ?? "tech"}
                    </span>

                    {renderStatusPill(session)}

                    {(session.total_pillars ?? 0) > 0 && (
                      <span className="inline-flex items-center gap-1 text-xs text-[var(--ink-secondary)] bg-[var(--surface-well)] border border-[var(--border-hairline)] px-2.5 py-0.5 rounded-[12px_4px_13px_5px/5px_12px_4px_12px]">
                        <span className="font-mono font-semibold text-[var(--ink-primary)]">
                          {session.covered_pillars_count ?? 0}/{session.total_pillars}
                        </span>{" "}
                        <span>Solid</span>
                      </span>
                    )}
                  </div>

                  <h3 className="font-display text-xl font-bold text-[var(--ink-primary)] tracking-tight truncate">
                    {session.source_title && session.source_title.trim()
                      ? session.source_title
                      : `Teaching Session ${session.id.slice(0, 8)}`}
                  </h3>

                  <div className="flex items-center gap-2 text-xs font-mono text-[var(--ink-muted)]">
                    <Calendar className="w-3.5 h-3.5" />
                    <span>{formatDate(session.created_at)}</span>
                  </div>
                </div>

                <div className="shrink-0 w-full md:w-auto">
                  {isCompleted ? (
                    <button
                      type="button"
                      onClick={() => onSelectSession(session)}
                      className="w-full md:w-auto btn-ink"
                    >
                      <span>View Debrief</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={() => onSelectSession(session)}
                      className="w-full md:w-auto btn-brush"
                    >
                      <span>Resume Session</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </div>

              {group.older.length > 0 && (
                <div className="mt-4 pt-3 border-t border-dashed border-[var(--border-hairline)]">
                  <button
                    type="button"
                    aria-expanded={isExpanded}
                    onClick={() =>
                      setExpandedTopics((prev) => ({
                        ...prev,
                        [group.sourceId]: !prev[group.sourceId],
                      }))
                    }
                    className="inline-flex items-center gap-1.5 font-serif text-xs font-semibold text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] transition-colors"
                  >
                    {isExpanded ? (
                      <ChevronDown className="w-4 h-4" />
                    ) : (
                      <ChevronRight className="w-4 h-4" />
                    )}
                    <span>
                      {group.older.length} earlier attempt{group.older.length === 1 ? "" : "s"}
                    </span>
                  </button>

                  <AnimatePresence initial={false}>
                    {isExpanded && (
                      <motion.ul
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: "auto" }}
                        exit={{ opacity: 0, height: 0 }}
                        transition={{ duration: 0.16, ease: "easeOut" }}
                        className="mt-2.5 space-y-2 overflow-hidden"
                      >
                        {group.older.map((attempt) => {
                          const attemptCompleted = attempt.status === "completed";
                          return (
                            <li
                              key={attempt.id}
                              className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 bg-[var(--surface-well)] border border-[var(--border-faint)] rounded-xl text-xs"
                            >
                              <div className="flex flex-wrap items-center gap-2 min-w-0">
                                {renderStatusPill(attempt)}
                                {(attempt.total_pillars ?? 0) > 0 && (
                                  <span className="font-mono text-[11px] text-[var(--ink-secondary)]">
                                    {attempt.covered_pillars_count ?? 0}/{attempt.total_pillars}{" "}
                                    Solid
                                  </span>
                                )}
                                <span className="font-mono text-[11px] text-[var(--ink-muted)]">
                                  {formatDate(attempt.created_at)}
                                </span>
                              </div>
                              <button
                                type="button"
                                onClick={() => onSelectSession(attempt)}
                                className="btn-ink text-xs py-1 px-2.5"
                              >
                                <span>{attemptCompleted ? "View Debrief" : "Resume"}</span>
                                <ArrowRight className="w-3 h-3" />
                              </button>
                            </li>
                          );
                        })}
                      </motion.ul>
                    )}
                  </AnimatePresence>
                </div>
              )}
            </article>
          );
        })}
      </div>

      {/* Pagination Controls */}
      {(offset > 0 || hasMore) && (
        <div className="flex items-center justify-between pt-4 border-t border-dashed border-[var(--border-hairline)]">
          <button
            type="button"
            disabled={offset === 0}
            onClick={() => setOffset((prev) => Math.max(0, prev - pageSize))}
            className="btn-ink text-xs py-1.5 px-3 disabled:opacity-40"
          >
            Previous
          </button>
          <span className="text-xs font-sans text-[var(--ink-muted)]">
            Page <span className="font-mono">{Math.floor(offset / pageSize) + 1}</span>
          </span>
          <button
            type="button"
            disabled={!hasMore}
            onClick={() => setOffset((prev) => prev + pageSize)}
            className="btn-ink text-xs py-1.5 px-3 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
