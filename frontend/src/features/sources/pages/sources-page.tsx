import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BookOpen,
  Clock,
  GraduationCap,
  Import,
  Library,
  LogOut,
  Network,
  TrendingUp,
  Zap,
} from "lucide-react";

import { AuthPanel } from "../../auth/auth-panel";
import { useAuth } from "../../auth/auth-provider";
import { KnowledgeGraphCanvas } from "../../knowledge-graph/components/knowledge-graph-canvas";
import {
  createSession,
  getSession,
  getUserProfile,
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
  const [selectedDomain, setSelectedDomain] = useState<DomainType | "all">("all");
  const [readingArticle, setReadingArticle] = useState<CuratedSource | SourceDetail | null>(null);
  const [readingLoading, setReadingLoading] = useState(false);
  const [activeSession, setActiveSession] = useState<TeachingSessionDetail | null>(null);
  const [teachingLoading, setTeachingLoading] = useState(false);
  const [teachingError, setTeachingError] = useState<string | null>(null);
  const [offset, setOffset] = useState(0);
  const [signOutError, setSignOutError] = useState<string | null>(null);

  const token = session?.access_token ?? "";
  const userId = session?.user.id ?? "";

  // Queries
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

  const profileQuery = useQuery({
    queryKey: ["user_profile", userId],
    queryFn: () => getUserProfile(token),
    enabled: Boolean(token),
  });

  // Mutations
  const ingestMutation = useMutation({
    mutationFn: (input: SourceIngestInput) => ingestSource(token, input),
    onSuccess: async (createdSource) => {
      await queryClient.invalidateQueries({ queryKey: ["my_sources", userId] });
      // Fetch details and open in Reader view immediately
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
      <main className="page-shell bg-[#0B0F17] text-[#F9FAFB]">
        <section className="setup-panel p-8 bg-[#111827] border border-[#374151] rounded-2xl max-w-lg mx-auto">
          <h1 className="text-2xl font-bold text-[#F9FAFB] mb-2 font-serif">
            Supabase Configuration Required
          </h1>
          <p className="text-sm text-[#9CA3AF]">
            Configure <code className="text-[#3B82F6]">VITE_SUPABASE_URL</code> and{" "}
            <code className="text-[#3B82F6]">VITE_SUPABASE_PUBLISHABLE_KEY</code> in your
            environment to run Kvasa.
          </p>
        </section>
      </main>
    );
  }

  if (loading) {
    return (
      <main className="page-shell bg-[#0B0F17] text-[#F9FAFB] flex items-center justify-center min-h-screen">
        <p className="text-sm text-[#9CA3AF] font-mono">Initializing Cognitive Studio...</p>
      </main>
    );
  }

  if (!session) {
    return (
      <main className="page-shell bg-[#0B0F17] text-[#F9FAFB] flex items-center justify-center min-h-screen p-6">
        <div className="w-full max-w-md space-y-6">
          <div className="text-center space-y-2">
            <div className="inline-flex items-center justify-center w-12 h-12 bg-[#3B82F6]/10 border border-[#3B82F6]/20 rounded-xl text-[#3B82F6] mb-2">
              <GraduationCap className="w-6 h-6" />
            </div>
            <h1 className="text-3xl font-bold tracking-tight text-[#F9FAFB] font-serif">Kvasa</h1>
            <p className="text-xs text-[#9CA3AF]">Open-Source Learn-by-Teaching AI Platform</p>
          </div>
          <AuthPanel />
        </div>
      </main>
    );
  }

  return (
    <div className="min-h-screen bg-cognitive-grid text-[#F9FAFB] flex flex-col font-sans">
      {/* Workspace Header */}
      <header className="border-b border-[#1F2937] bg-[#0B0F17]/90 sticky top-0 z-30 backdrop-blur-md px-6 py-3.5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-[#3B82F6]/20 border border-[#3B82F6]/30 text-[#3B82F6]">
            <GraduationCap className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-serif font-bold tracking-tight text-[#F9FAFB]">
                Kvasa
              </h1>
              <span className="font-mono text-[10px] uppercase tracking-wider px-1.5 py-0.5 bg-[#1F2937] text-[#9CA3AF] rounded">
                COGNITIVE STUDIO
              </span>
            </div>
            <p className="text-[11px] text-[#9CA3AF] hidden sm:block">Learn-by-Teaching Studio</p>
          </div>
        </div>

        {/* Student Level & XP HUD Pill */}
        {profileQuery.data && (
          <div className="flex items-center gap-3 px-3.5 py-1.5 bg-[#111827] border border-[#374151] rounded-full text-xs shadow-inner">
            <div className="flex items-center gap-1.5 text-[#9CA3AF] font-mono">
              <TrendingUp className="w-3.5 h-3.5 text-[#3B82F6]" />
              <span>LVL {profileQuery.data.student_level}</span>
            </div>
            <div className="flex items-center gap-1 text-[#F59E0B]">
              <Zap className="w-3.5 h-3.5 fill-current" />
              <span className="font-mono font-semibold">{profileQuery.data.xp} XP</span>
            </div>
            <div className="w-16 sm:w-24 h-1.5 bg-[#1F2937] rounded-full overflow-hidden">
              <div
                className="h-full bg-[#F59E0B] rounded-full transition-all duration-500"
                style={{
                  width: `${Math.min(
                    100,
                    Math.max(0, ((250 - profileQuery.data.xp_to_next_level) / 250) * 100),
                  )}%`,
                }}
              />
            </div>
          </div>
        )}

        <div className="flex items-center gap-4">
          <span className="text-xs text-[#9CA3AF] hidden md:inline truncate max-w-xs font-mono">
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
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-[#111827] border border-[#374151] hover:border-[#4B5563] hover:text-white text-[#D1D5DB] rounded-lg transition-colors"
          >
            <LogOut className="w-3.5 h-3.5" />
            <span>Sign out</span>
          </button>
        </div>
      </header>

      {signOutError && (
        <div className="bg-rose-950/40 border-b border-rose-900 px-6 py-2 text-xs text-rose-300">
          {signOutError}
        </div>
      )}

      {/* Main Workspace Body */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-6 py-8 space-y-6">
        {teachingError && (
          <div className="flex items-center gap-2 p-3 bg-rose-950/80 border border-rose-800 rounded-xl text-rose-200 text-xs">
            <span>{teachingError}</span>
          </div>
        )}

        {activeSession ? (
          <TeachingStudio
            initialSession={activeSession}
            onBack={() => setActiveSession(null)}
            onViewInGraph={() => {
              setActiveSession(null);
              setActiveTab("knowledge-graph");
            }}
            userProfile={profileQuery.data}
            onEvaluate={() => {
              void queryClient.invalidateQueries({ queryKey: ["user_profile"] });
              void queryClient.invalidateQueries({ queryKey: ["knowledge_graph"] });
              void queryClient.invalidateQueries({ queryKey: ["teaching_sessions"] });
            }}
            onProfileRefresh={() => {
              void queryClient.invalidateQueries({ queryKey: ["user_profile"] });
              void queryClient.invalidateQueries({ queryKey: ["knowledge_graph"] });
              void queryClient.invalidateQueries({ queryKey: ["teaching_sessions"] });
            }}
          />
        ) : readingArticle ? (
          <EditorialReader
            article={readingArticle}
            onBack={() => setReadingArticle(null)}
            onStartTeaching={handleStartTeaching}
          />
        ) : (
          <>
            {/* Top Navigation Tabs */}
            <div className="flex items-center justify-between border-b border-[#374151] pb-4">
              <nav className="flex space-x-2" aria-label="Sources Workspace Tabs">
                <button
                  type="button"
                  onClick={() => setActiveTab("curated")}
                  className={`flex items-center gap-2 px-4 py-2 text-xs font-medium rounded-lg transition-all ${
                    activeTab === "curated"
                      ? "bg-[#3B82F6] text-white shadow-sm"
                      : "text-[#9CA3AF] hover:text-[#F9FAFB] hover:bg-[#1F2937]"
                  }`}
                >
                  <BookOpen className="w-4 h-4" />
                  <span>Curated Feed</span>
                </button>

                <button
                  type="button"
                  onClick={() => setActiveTab("my-sources")}
                  className={`flex items-center gap-2 px-4 py-2 text-xs font-medium rounded-lg transition-all ${
                    activeTab === "my-sources"
                      ? "bg-[#3B82F6] text-white shadow-sm"
                      : "text-[#9CA3AF] hover:text-[#F9FAFB] hover:bg-[#1F2937]"
                  }`}
                >
                  <Library className="w-4 h-4" />
                  <span>My Sources</span>
                </button>

                <button
                  type="button"
                  onClick={() => setActiveTab("ingest")}
                  className={`flex items-center gap-2 px-4 py-2 text-xs font-medium rounded-lg transition-all ${
                    activeTab === "ingest"
                      ? "bg-[#3B82F6] text-white shadow-sm"
                      : "text-[#9CA3AF] hover:text-[#F9FAFB] hover:bg-[#1F2937]"
                  }`}
                >
                  <Import className="w-4 h-4" />
                  <span>Ingest Source</span>
                </button>

                <button
                  type="button"
                  onClick={() => setActiveTab("knowledge-graph")}
                  className={`flex items-center gap-2 px-4 py-2 text-xs font-medium rounded-lg transition-all ${
                    activeTab === "knowledge-graph"
                      ? "bg-[#3B82F6] text-white shadow-sm"
                      : "text-[#9CA3AF] hover:text-[#F9FAFB] hover:bg-[#1F2937]"
                  }`}
                >
                  <Network className="w-4 h-4" />
                  <span>Knowledge Graph</span>
                </button>

                <button
                  type="button"
                  onClick={() => setActiveTab("session-history")}
                  className={`flex items-center gap-2 px-4 py-2 text-xs font-medium rounded-lg transition-all ${
                    activeTab === "session-history"
                      ? "bg-[#3B82F6] text-white shadow-sm"
                      : "text-[#9CA3AF] hover:text-[#F9FAFB] hover:bg-[#1F2937]"
                  }`}
                >
                  <Clock className="w-4 h-4" />
                  <span>Session History</span>
                </button>
              </nav>

              {(readingLoading || teachingLoading) && (
                <span className="text-xs text-[#3B82F6] animate-pulse">
                  {teachingLoading ? "Launching Teaching Studio..." : "Opening article..."}
                </span>
              )}
            </div>

            {/* Tab Views */}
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
                onStartTeachingSource={handleStartTeachingSourceId}
                onNavigateCurated={() => setActiveTab("curated")}
              />
            )}

            {activeTab === "session-history" && (
              <SessionHistory
                onSelectSession={async (session) => {
                  try {
                    setTeachingLoading(true);
                    setTeachingError(null);
                    const detail = await getSession(token, session.id);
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
          </>
        )}
      </main>
    </div>
  );
}
