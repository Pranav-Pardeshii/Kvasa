import { useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "motion/react";
import { Feather, Loader2, X } from "lucide-react";

import { AuthPanel } from "../../auth/auth-panel";
import { useAuth } from "../../auth/auth-provider";
import { KnowledgeGraphCanvas } from "../../knowledge-graph/components/knowledge-graph-canvas";
import type { ConceptNodeStatus } from "../../knowledge-graph/types/graph-types";
import { TopNavBar, type WorkspaceTab } from "../../navigation/top-nav-bar";
import {
  createSession,
  getSession,
  getVaultTelemetry,
  type TeachingSessionDetail,
} from "../../sessions/api/sessions-api";
import { SessionHistory } from "../../sessions/components/session-history";
import { TeachingStudio } from "../../sessions/pages/teaching-studio";
import { PaletteToggle } from "../../theme/palette-toggle";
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

  const [activeTab, setActiveTab] = useState<WorkspaceTab>("curated");
  const [showIngestModal, setShowIngestModal] = useState(false);
  const [graphStatusFilter, setGraphStatusFilter] = useState<ConceptNodeStatus | "all">("all");
  const [selectedDomain, setSelectedDomain] = useState<DomainType | "all">("all");
  const [readingArticle, setReadingArticle] = useState<CuratedSource | SourceDetail | null>(null);
  const [readingLoading, setReadingLoading] = useState(false);
  const [activeSession, setActiveSession] = useState<TeachingSessionDetail | null>(null);
  const [teachingLoading, setTeachingLoading] = useState(false);
  const [teachingError, setTeachingError] = useState<string | null>(null);
  const [offset, setOffset] = useState(0);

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
      setShowIngestModal(false);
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
    setTeachingError(null);
    try {
      if ("content_markdown" in source) {
        setReadingArticle(source);
      } else {
        const detail = await getSourceDetail(token, source.id);
        setReadingArticle(detail);
      }
    } catch (err: unknown) {
      setTeachingError(err instanceof Error ? err.message : "Failed to open source reader.");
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

  const handleStartTeachingSourceId = async (sourceId: string) => {
    if (!token) return;
    setTeachingLoading(true);
    setTeachingError(null);
    try {
      const sessionDetail = await createSession(token, sourceId, { resumeActive: true });
      void queryClient.invalidateQueries({ queryKey: ["teaching_sessions"] });
      setActiveSession(sessionDetail);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to start teaching session.";
      setTeachingError(msg);
    } finally {
      setTeachingLoading(false);
    }
  };

  const handleStartTeaching = (article: CuratedSource | SourceDetail) =>
    handleStartTeachingSourceId(article.id);

  if (!configured) {
    return (
      <main className="page-shell text-[var(--ink-primary)] flex items-center justify-center min-h-screen p-6">
        <section className="sketch-box p-8 max-w-lg mx-auto">
          <h1 className="text-2xl font-display font-bold text-[var(--ink-primary)] mb-2">
            Supabase Configuration Required
          </h1>
          <p className="text-sm text-[var(--ink-secondary)]">
            Configure <code className="font-mono text-[var(--oil-primary)]">VITE_SUPABASE_URL</code>{" "}
            and{" "}
            <code className="font-mono text-[var(--oil-primary)]">
              VITE_SUPABASE_PUBLISHABLE_KEY
            </code>{" "}
            in your environment to run Kvasa.
          </p>
        </section>
      </main>
    );
  }

  if (loading) {
    return (
      <main className="page-shell text-[var(--ink-primary)] flex items-center justify-center min-h-screen">
        <div className="flex items-center gap-2.5 text-sm text-[var(--ink-secondary)]">
          <Loader2 className="w-4 h-4 animate-spin text-[var(--oil-primary)]" />
          <span>Initializing Cognitive Studio...</span>
        </div>
      </main>
    );
  }

  if (!session) {
    return (
      <main className="page-shell text-[var(--ink-primary)] flex flex-col min-h-screen p-6">
        <div className="flex justify-end max-w-6xl w-full mx-auto">
          <PaletteToggle />
        </div>
        <div className="flex-1 flex items-center justify-center py-6">
          <div className="w-full max-w-md space-y-6">
            <div className="text-center space-y-2">
              <div className="inline-flex items-center justify-center w-12 h-12 bg-[var(--oil-primary-wash)] border-[1.5px] border-[var(--oil-primary-border)] rounded-[14px_18px_15px_17px/16px_14px_17px_15px] text-[var(--oil-primary)] mb-1">
                <Feather className="w-6 h-6" />
              </div>
              <h1 className="text-4xl font-hand font-bold tracking-tight text-[var(--ink-primary)]">
                Kvasa
              </h1>
              <p className="font-serif text-sm text-[var(--ink-secondary)]">
                Open-Source Learn-by-Teaching Cognitive Studio
              </p>
            </div>
            <AuthPanel />
          </div>
        </div>
      </main>
    );
  }

  const handleSelectWorkspaceTab = (tab: WorkspaceTab) => {
    setActiveSession(null);
    setReadingArticle(null);
    if (tab === "knowledge-graph") {
      setGraphStatusFilter("all");
    }
    setActiveTab(tab);
  };

  const handleBrandClick = () => {
    setActiveSession(null);
    setReadingArticle(null);
    setActiveTab("curated");
  };

  const handleNavigateFormingGraph = () => {
    setActiveSession(null);
    setReadingArticle(null);
    setGraphStatusFilter("forming");
    setActiveTab("knowledge-graph");
  };

  const inFocusedView = Boolean(activeSession || readingArticle);

  return (
    <div className="min-h-screen flex flex-col font-sans text-[var(--ink-primary)]">
      <TopNavBar
        activeTab={activeTab}
        inFocusedView={inFocusedView}
        onSelectTab={handleSelectWorkspaceTab}
        onBrandClick={handleBrandClick}
        onNavigateFormingGraph={handleNavigateFormingGraph}
        userEmail={session.user.email}
        telemetry={telemetryQuery.data}
        onSignOut={signOut}
      />

      {activeSession ? (
        <div className="pb-20 md:pb-0">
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
        </div>
      ) : readingArticle ? (
        <main className="p-4 sm:p-6 lg:p-8 pb-24 md:pb-8">
          <div className="max-w-4xl mx-auto">
            <EditorialReader
              article={readingArticle}
              onBack={() => setReadingArticle(null)}
              onStartTeaching={handleStartTeaching}
            />
          </div>
        </main>
      ) : (
        <main className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 py-8 pb-24 md:pb-8">
          {teachingError && (
            <div
              role="alert"
              className="mb-4 flex items-center gap-2 p-3.5 bg-[var(--oil-sienna-wash)] border border-[var(--oil-sienna-border)] rounded-xl text-[var(--oil-sienna)] text-xs"
            >
              <span>{teachingError}</span>
            </div>
          )}

          {(readingLoading || teachingLoading) && (
            <div className="mb-4 flex items-center gap-2 px-4 py-2 sketch-box text-xs text-[var(--oil-primary)] animate-pulse">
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
              onNavigateIngest={() => {
                ingestMutation.reset();
                setShowIngestModal(true);
              }}
              offset={offset}
              onOffsetChange={setOffset}
              pageSize={PAGE_SIZE}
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
      )}

      {/* Radix Dialog Import Source Modal */}
      <Dialog.Root
        open={showIngestModal}
        onOpenChange={(open) => {
          if (!open && ingestMutation.isPending) return;
          setShowIngestModal(open);
        }}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-50 bg-[var(--backdrop)] backdrop-blur-xs" />
          <Dialog.Content
            asChild
            className="fixed left-1/2 top-1/2 z-50 w-[calc(100%-2rem)] max-w-2xl -translate-x-1/2 -translate-y-1/2 max-h-[90vh] overflow-y-auto focus:outline-none"
          >
            <motion.div
              initial={{ opacity: 0, y: 12, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              transition={{ duration: 0.18, ease: "easeOut" }}
              className="relative"
            >
              <Dialog.Title className="sr-only">Ingest Source for Teaching</Dialog.Title>
              <Dialog.Description className="sr-only">
                Import an article URL or paste raw markdown to generate a hidden evaluation rubric.
              </Dialog.Description>
              <Dialog.Close asChild>
                <button
                  type="button"
                  disabled={ingestMutation.isPending}
                  aria-label="Close ingest modal"
                  className="absolute top-5 right-5 z-10 p-1.5 text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] hover:bg-[var(--surface-hover)] rounded-lg transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
              </Dialog.Close>
              <SourceIngestForm
                busy={ingestMutation.isPending}
                error={ingestMutation.error?.message}
                onSubmit={async (input) => {
                  await ingestMutation.mutateAsync(input);
                }}
              />
            </motion.div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
