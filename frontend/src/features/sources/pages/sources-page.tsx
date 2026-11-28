import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BookOpen,
  Clock,
  GraduationCap,
  Import,
  Library,
  Loader2,
  LogOut,
  Menu,
  Network,
  X,
} from "lucide-react";

import { AuthPanel } from "../../auth/auth-panel";
import { useAuth } from "../../auth/auth-provider";
import { KnowledgeGraphCanvas } from "../../knowledge-graph/components/knowledge-graph-canvas";
import type { ConceptNodeStatus } from "../../knowledge-graph/types/graph-types";
import {
  createSession,
  getSession,
  getVaultTelemetry,
  type TeachingSessionDetail,
} from "../../sessions/api/sessions-api";
import { SessionHistory } from "../../sessions/components/session-history";
import { TeachingStudio } from "../../sessions/pages/teaching-studio";
import {
  deleteSource,
  getSourceDetail,
  ingestSource,
  listCuratedSources,
  listUserSources,
  type CuratedSource,
  type DomainType,
  type Source,
  type SourceDetail,
  type SourceIngestInput,
} from "../api/sources-api";
import { CuratedFeed } from "../components/curated-feed";
import { EditorialReader } from "../components/editorial-reader";
import { MySources } from "../components/my-sources";
import { SourceIngestForm } from "../components/source-ingest-form";

const PAGE_SIZE = 20;

export function SourcesPage() {
  const { configured, loading, session, signOut } = useAuth();
  const queryClient = useQueryClient();

  const [activeTab, setActiveTab] = useState<
    "curated" | "my-sources" | "ingest" | "knowledge-graph" | "session-history"
  >("curated");
  const [graphStatusFilter, setGraphStatusFilter] = useState<ConceptNodeStatus | "all">("all");
  const [selectedDomain, setSelectedDomain] = useState<DomainType | "all">("all");
  const [readingArticle, setReadingArticle] = useState<CuratedSource | SourceDetail | null>(null);
  const [readingLoading, setReadingLoading] = useState(false);
  const [activeSession, setActiveSession] = useState<TeachingSessionDetail | null>(null);
  const [teachingLoading, setTeachingLoading] = useState(false);
  const [teachingError, setTeachingError] = useState<string | null>(null);
  const [offset, setOffset] = useState(0);
  const [signOutError, setSignOutError] = useState<string | null>(null);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  const token = session?.access_token ?? "";
  const userId = session?.user.id ?? "";

  const curatedQuery = useQuery({
    queryKey: ["curated_sources", selectedDomain],
    queryFn: () => listCuratedSources(token, selectedDomain === "all" ? undefined : selectedDomain),
    enabled: Boolean(token),
  });

  const mySourcesQuery = useQuery({
    queryKey: ["my_sources", userId, offset],
    queryFn: () => listUserSources(token, offset, PAGE_SIZE),
    enabled: Boolean(token),
  });

  const telemetryQuery = useQuery({
    queryKey: ["vault_telemetry", userId],
    queryFn: () => getVaultTelemetry(token),
    enabled: Boolean(token),
  });

  const ingestMutation = useMutation({
    mutationFn: (input: SourceIngestInput) => ingestSource(token, input),
    onSuccess: async (createdSource) => {
      await queryClient.invalidateQueries({ queryKey: ["my_sources", userId] });
      try {
        const detail = await getSourceDetail(token, createdSource.id);
        setReadingArticle(detail);
      } catch {
        setActiveTab("my-sources");
      }
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (sourceId: string) => deleteSource(token, sourceId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["my_sources", userId] });
    },
  });

  const handleOpenSourceDetail = async (source: Source | CuratedSource) => {
    setReadingLoading(true);
    try {
      if ("content_markdown" in source) {
        setReadingArticle(source);
      } else {
        const detail = await getSourceDetail(token, source.id);
        setReadingArticle(detail);
      }
    } finally {
      setReadingLoading(false);
    }
  };

  const handleReReadSourceId = async (sourceId: string) => {
    if (!token) return;
    setReadingLoading(true);
    setActiveSession(null);
    try {
      const detail = await getSourceDetail(token, sourceId);
      setReadingArticle(detail);
    } catch (err: unknown) {
      setTeachingError(err instanceof Error ? err.message : "Failed to open source reader.");
    } finally {
      setReadingLoading(false);
    }
  };

  const handleStartTeaching = async (article: CuratedSource | SourceDetail) => {
    if (!token) return;
    setTeachingLoading(true);
    setTeachingError(null);
    try {
      const sessionDetail = await createSession(token, article.id);
      void queryClient.invalidateQueries({ queryKey: ["teaching_sessions"] });
      setActiveSession(sessionDetail);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to start teaching session.";
      setTeachingError(msg);
    } finally {
      setTeachingLoading(false);
    }
  };

  const handleStartTeachingSourceId = async (sourceId: string) => {
    if (!token) return;
    setTeachingLoading(true);
    setTeachingError(null);
    try {
      const sessionDetail = await createSession(token, sourceId);
      void queryClient.invalidateQueries({ queryKey: ["teaching_sessions"] });
      setActiveSession(sessionDetail);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to start teaching session.";
      setTeachingError(msg);
    } finally {
      setTeachingLoading(false);
    }
  };

  if (!configured) {
    return (
      <main className="page-shell bg-[#09090B] text-[#FAFAFA] flex items-center justify-center min-h-screen p-6">
        <section className="setup-panel p-8 bg-[#121215] border border-[#27272A] rounded-2xl max-w-lg mx-auto">
          <h1 className="text-2xl font-bold text-[#FAFAFA] mb-2 font-sans">
            Supabase Configuration Required
          </h1>
          <p className="text-sm text-[#A1A1AA]">
            Configure <code className="text-[#10B981]">VITE_SUPABASE_URL</code> and{" "}
            <code className="text-[#10B981]">VITE_SUPABASE_PUBLISHABLE_KEY</code> in your
            environment to run Kvasa.
          </p>
        </section>
      </main>
    );
  }

  if (loading) {
    return (
      <main className="page-shell bg-[#09090B] text-[#FAFAFA] flex items-center justify-center min-h-screen">
        <div className="flex items-center gap-2.5 text-sm text-[#A1A1AA]">
          <Loader2 className="w-4 h-4 animate-spin text-[#10B981]" />
          <span>Initializing Cognitive Studio...</span>
        </div>
      </main>
    );
  }

  if (!session) {
    return (
      <main className="page-shell bg-[#09090B] text-[#FAFAFA] flex items-center justify-center min-h-screen p-6">
        <div className="w-full max-w-md space-y-6">
          <div className="text-center space-y-2">
            <div className="inline-flex items-center justify-center w-12 h-12 bg-[#10B981]/15 border border-[#10B981]/30 rounded-2xl text-[#10B981] mb-2">
              <GraduationCap className="w-6 h-6" />
            </div>
            <h1 className="text-3xl font-bold tracking-tight text-[#FAFAFA] font-sans">Kvasa</h1>
            <p className="text-xs text-[#A1A1AA]">Open-Source Learn-by-Teaching Cognitive Studio</p>
          </div>
          <AuthPanel />
        </div>
      </main>
    );
  }

  // 1. Full-Viewport Focused Teaching Mode
  if (activeSession) {
    return (
      <TeachingStudio
        initialSession={activeSession}
        onBack={() => setActiveSession(null)}
        onViewInGraph={() => {
          setActiveSession(null);
          setGraphStatusFilter("all");
          setActiveTab("knowledge-graph");
        }}
        onReReadSource={(sourceId) => void handleReReadSourceId(sourceId)}
        vaultTelemetry={telemetryQuery.data}
        onEvaluate={() => {
          void queryClient.invalidateQueries({ queryKey: ["vault_telemetry"] });
          void queryClient.invalidateQueries({ queryKey: ["knowledge_graph"] });
          void queryClient.invalidateQueries({ queryKey: ["teaching_sessions"] });
        }}
        onProfileRefresh={() => {
          void queryClient.invalidateQueries({ queryKey: ["vault_telemetry"] });
          void queryClient.invalidateQueries({ queryKey: ["knowledge_graph"] });
          void queryClient.invalidateQueries({ queryKey: ["teaching_sessions"] });
        }}
      />
    );
  }

  // 2. Full-Viewport Focused Editorial Reader Mode
  if (readingArticle) {
    return (
      <main className="min-h-screen bg-[#09090B] text-[#FAFAFA] p-4 sm:p-6 lg:p-8">
        <div className="max-w-4xl mx-auto">
          <EditorialReader
            article={readingArticle}
            onBack={() => setReadingArticle(null)}
            onStartTeaching={handleStartTeaching}
          />
        </div>
      </main>
    );
  }

  const telemetry = telemetryQuery.data;
  const groundedTotal = (telemetry?.grounded_count ?? 0) + (telemetry?.synthesized_count ?? 0);

  // 3. Browsing Workspace: Left-Rail Desktop App Shell
  return (
    <div className="min-h-screen bg-[#09090B] text-[#FAFAFA] flex flex-col lg:flex-row font-sans">
      {/* Compact Mobile Header Bar (< lg) */}
      <header className="lg:hidden flex items-center justify-between px-5 py-3.5 bg-[#121215] border-b border-[#27272A]">
        <div className="flex items-center gap-2.5">
          <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-[#10B981]/15 border border-[#10B981]/30 text-[#10B981]">
            <GraduationCap className="w-4 h-4" />
          </div>
          <div>
            <h1 className="text-base font-bold tracking-tight text-[#FAFAFA] font-sans">Kvasa</h1>
          </div>
        </div>
        <button
          type="button"
          aria-expanded={mobileNavOpen}
          aria-label="Toggle navigation"
          onClick={() => setMobileNavOpen((open) => !open)}
          className="p-1.5 text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#18181B] rounded-lg border border-[#27272A] transition-colors"
        >
          {mobileNavOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </header>

      {/* Left Sidebar */}
      <aside
        className={`lg:w-64 lg:shrink-0 border-b lg:border-b-0 lg:border-r border-[#27272A] bg-[#121215] p-5 flex flex-col justify-between ${
          mobileNavOpen ? "flex" : "hidden lg:flex"
        }`}
      >
        <div className="space-y-6">
          <div className="hidden lg:flex items-center gap-3">
            <div className="flex items-center justify-center w-9 h-9 rounded-xl bg-[#10B981]/15 border border-[#10B981]/30 text-[#10B981]">
              <GraduationCap className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-[#FAFAFA] font-sans">Kvasa</h1>
              <p className="text-[11px] text-[#71717A]">Learn-by-Teaching</p>
            </div>
          </div>

          <nav aria-label="Sources Workspace Tabs" className="space-y-1.5 lg:mt-6">
            <button
              type="button"
              onClick={() => {
                setActiveTab("curated");
                setMobileNavOpen(false);
              }}
              className={`w-full flex items-center gap-3 px-3.5 py-2.5 text-sm font-medium rounded-xl transition-all ${
                activeTab === "curated"
                  ? "bg-[#10B981]/15 text-[#10B981] border border-[#10B981]/30 font-semibold"
                  : "text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#18181B] border border-transparent"
              }`}
            >
              <BookOpen className="w-4 h-4 shrink-0" />
              <span>Curated Feed</span>
            </button>

            <button
              type="button"
              onClick={() => {
                setActiveTab("my-sources");
                setMobileNavOpen(false);
              }}
              className={`w-full flex items-center gap-3 px-3.5 py-2.5 text-sm font-medium rounded-xl transition-all ${
                activeTab === "my-sources"
                  ? "bg-[#10B981]/15 text-[#10B981] border border-[#10B981]/30 font-semibold"
                  : "text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#18181B] border border-transparent"
              }`}
            >
              <Library className="w-4 h-4 shrink-0" />
              <span>My Sources</span>
            </button>

            <button
              type="button"
              onClick={() => {
                setActiveTab("ingest");
                setMobileNavOpen(false);
              }}
              className={`w-full flex items-center gap-3 px-3.5 py-2.5 text-sm font-medium rounded-xl transition-all ${
                activeTab === "ingest"
                  ? "bg-[#10B981]/15 text-[#10B981] border border-[#10B981]/30 font-semibold"
                  : "text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#18181B] border border-transparent"
              }`}
            >
              <Import className="w-4 h-4 shrink-0" />
              <span>Ingest Source</span>
            </button>

            <button
              type="button"
              onClick={() => {
                setGraphStatusFilter("all");
                setActiveTab("knowledge-graph");
                setMobileNavOpen(false);
              }}
              className={`w-full flex items-center gap-3 px-3.5 py-2.5 text-sm font-medium rounded-xl transition-all ${
                activeTab === "knowledge-graph"
                  ? "bg-[#10B981]/15 text-[#10B981] border border-[#10B981]/30 font-semibold"
                  : "text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#18181B] border border-transparent"
              }`}
            >
              <Network className="w-4 h-4 shrink-0" />
              <span>Knowledge Graph</span>
            </button>

            <button
              type="button"
              onClick={() => {
                setActiveTab("session-history");
                setMobileNavOpen(false);
              }}
              className={`w-full flex items-center gap-3 px-3.5 py-2.5 text-sm font-medium rounded-xl transition-all ${
                activeTab === "session-history"
                  ? "bg-[#10B981]/15 text-[#10B981] border border-[#10B981]/30 font-semibold"
                  : "text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#18181B] border border-transparent"
              }`}
            >
              <Clock className="w-4 h-4 shrink-0" />
              <span>Session History</span>
            </button>
          </nav>
        </div>

        {/* Bottom of Sidebar: Calm Vault Telemetry & User Session */}
        <div className="space-y-4 pt-6">
          {telemetry && (
            <div
              className="p-3 bg-[#18181B] border border-[#27272A] rounded-xl text-xs space-y-2"
              aria-label="Vault Telemetry"
            >
              <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[#A1A1AA]">
                <span className="text-[#10B981] font-medium">
                  <span className="font-mono">{groundedTotal}</span> Grounded
                </span>
                <span className="text-[#27272A]">•</span>
                <button
                  type="button"
                  onClick={() => {
                    setGraphStatusFilter("forming");
                    setActiveTab("knowledge-graph");
                    setMobileNavOpen(false);
                  }}
                  className="text-[#F59E0B] hover:underline font-medium cursor-pointer"
                >
                  <span className="font-mono">{telemetry.forming_count}</span> Forming
                </button>
                <span className="text-[#27272A]">•</span>
                <span className="text-[#FAFAFA] font-medium">
                  <span className="font-mono">{telemetry.total_synapses}</span> Synapses
                </span>
              </div>
            </div>
          )}

          <div className="w-full flex items-center justify-between pt-3 border-t border-[#27272A]">
            <span className="text-xs text-[#A1A1AA] truncate max-w-[130px]">
              {session.user.email}
            </span>
            <button
              type="button"
              onClick={async () => {
                try {
                  await signOut();
                } catch (cause) {
                  setSignOutError(cause instanceof Error ? cause.message : "Sign out failed");
                }
              }}
              className="flex items-center gap-1.5 px-2.5 py-1.5 text-xs font-medium text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#18181B] rounded-lg transition-colors"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span>Sign out</span>
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 max-w-5xl w-full mx-auto px-6 py-8">
        {signOutError && (
          <div className="mb-4 bg-rose-950/40 border border-rose-900 px-4 py-2.5 rounded-xl text-xs text-rose-300">
            {signOutError}
          </div>
        )}

        {teachingError && (
          <div className="mb-4 flex items-center gap-2 p-3.5 bg-rose-950/60 border border-rose-800 rounded-xl text-rose-200 text-xs">
            <span>{teachingError}</span>
          </div>
        )}

        {(readingLoading || teachingLoading) && (
          <div className="mb-4 flex items-center gap-2 px-4 py-2 bg-[#18181B] border border-[#27272A] rounded-xl text-xs text-[#10B981] animate-pulse">
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
            <span>
              {teachingLoading ? "Launching Teaching Studio..." : "Opening article in reader..."}
            </span>
          </div>
        )}

        {activeTab === "curated" && (
          <CuratedFeed
            articles={curatedQuery.data ?? []}
            loading={curatedQuery.isPending}
            selectedDomain={selectedDomain}
            onDomainChange={setSelectedDomain}
            onSelectArticle={handleOpenSourceDetail}
          />
        )}

        {activeTab === "my-sources" && (
          <MySources
            sourceList={mySourcesQuery.data}
            loading={mySourcesQuery.isPending}
            onSelectSource={handleOpenSourceDetail}
            onDeleteSource={async (sourceId) => {
              await deleteMutation.mutateAsync(sourceId);
            }}
            onNavigateIngest={() => setActiveTab("ingest")}
            offset={offset}
            onOffsetChange={setOffset}
            pageSize={PAGE_SIZE}
          />
        )}

        {activeTab === "ingest" && (
          <SourceIngestForm
            busy={ingestMutation.isPending}
            error={ingestMutation.error?.message}
            onSubmit={async (input) => {
              await ingestMutation.mutateAsync(input);
            }}
          />
        )}

        {activeTab === "knowledge-graph" && (
          <KnowledgeGraphCanvas
            initialStatusFilter={graphStatusFilter}
            onStartTeachingSource={handleStartTeachingSourceId}
            onNavigateCurated={() => setActiveTab("curated")}
          />
        )}

        {activeTab === "session-history" && (
          <SessionHistory
            onSelectSession={async (sess) => {
              try {
                setTeachingLoading(true);
                setTeachingError(null);
                const detail = await getSession(token, sess.id);
                setActiveSession(detail);
              } catch (err: unknown) {
                setTeachingError(
                  err instanceof Error ? err.message : "Failed to load session details.",
                );
              } finally {
                setTeachingLoading(false);
              }
            }}
            onBrowseFeed={() => setActiveTab("curated")}
          />
        )}
      </main>
    </div>
  );
}
