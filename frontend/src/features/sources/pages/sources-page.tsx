import { useEffect, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "motion/react";
import { AlertCircle, ArrowLeft, Feather, Loader2, RotateCcw, X } from "lucide-react";
import {
  Outlet,
  useLocation,
  useNavigate,
  useOutletContext,
  useParams,
  useSearchParams,
} from "react-router";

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
  type VaultTelemetryResponse,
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

const VALID_GRAPH_STATUSES = new Set<ConceptNodeStatus>([
  "synthesized",
  "grounded",
  "forming",
  "misaligned",
]);

interface ShellOutletContext {
  openIngestModal: () => void;
  telemetry: VaultTelemetryResponse | undefined;
}

function getActiveTabFromPath(pathname: string): {
  activeTab: WorkspaceTab;
  inFocusedView: boolean;
} {
  if (pathname.startsWith("/library")) {
    return { activeTab: "my-sources", inFocusedView: false };
  }
  if (pathname.startsWith("/graph")) {
    return { activeTab: "knowledge-graph", inFocusedView: false };
  }
  if (pathname.startsWith("/history")) {
    return { activeTab: "session-history", inFocusedView: false };
  }
  if (pathname.startsWith("/read/") || pathname.startsWith("/studio/")) {
    return { activeTab: "curated", inFocusedView: true };
  }
  return { activeTab: "curated", inFocusedView: false };
}

function toError(err: unknown, fallback: string): Error | null {
  if (!err) return null;
  return err instanceof Error ? err : new Error(fallback);
}

export function SourcesPage() {
  const { configured, loading, session, signOut } = useAuth();
  const queryClient = useQueryClient();
  const location = useLocation();
  const navigate = useNavigate();

  const [showIngestModal, setShowIngestModal] = useState(false);

  const token = session?.access_token ?? "";
  const userId = session?.user.id ?? "";

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "auto" });
  }, [location.pathname]);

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
        queryClient.setQueryData(["source_detail", createdSource.id], detail);
        navigate(`/read/${createdSource.id}`);
      } catch {
        navigate("/library");
      }
    },
  });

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

  const { activeTab, inFocusedView } = getActiveTabFromPath(location.pathname);

  const handleSelectWorkspaceTab = (tab: WorkspaceTab) => {
    switch (tab) {
      case "my-sources":
        navigate("/library");
        break;
      case "knowledge-graph":
        navigate("/graph");
        break;
      case "session-history":
        navigate("/history");
        break;
      case "curated":
      default:
        navigate("/feed");
        break;
    }
  };

  const handleBrandClick = () => {
    navigate("/feed");
  };

  const handleNavigateFormingGraph = () => {
    navigate("/graph?status=forming");
  };

  const openIngestModal = () => {
    ingestMutation.reset();
    setShowIngestModal(true);
  };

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

      <Outlet
        context={
          {
            openIngestModal,
            telemetry: telemetryQuery.data,
          } satisfies ShellOutletContext
        }
      />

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
          <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-[calc(100%-2rem)] max-w-2xl -translate-x-1/2 -translate-y-1/2 max-h-[90vh] overflow-y-auto focus:outline-none">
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

export function FeedRoute() {
  const { session } = useAuth();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [selectedDomain, setSelectedDomain] = useState<DomainType | "all">("all");
  const token = session?.access_token ?? "";

  const curatedQuery = useQuery({
    queryKey: ["curated_sources", selectedDomain],
    queryFn: () => listCuratedSources(token, selectedDomain === "all" ? undefined : selectedDomain),
    enabled: Boolean(token),
  });

  const handleOpenArticle = (article: CuratedSource) => {
    queryClient.setQueryData(["source_detail", article.id], article);
    navigate(`/read/${article.id}`);
  };

  return (
    <main className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 py-8 pb-24 md:pb-8">
      <CuratedFeed
        articles={curatedQuery.data ?? []}
        loading={curatedQuery.isPending}
        error={toError(curatedQuery.error, "Failed to load curated articles.")}
        onRetry={() => void curatedQuery.refetch()}
        selectedDomain={selectedDomain}
        onDomainChange={setSelectedDomain}
        onSelectArticle={handleOpenArticle}
      />
    </main>
  );
}

export function LibraryRoute() {
  const { session } = useAuth();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const { openIngestModal } = useOutletContext<ShellOutletContext>();
  const [offset, setOffset] = useState(0);

  const token = session?.access_token ?? "";
  const userId = session?.user.id ?? "";

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "auto" });
  }, [location.pathname]);

  const mySourcesQuery = useQuery({
    queryKey: ["my_sources", userId, offset],
    queryFn: () => listUserSources(token, offset, PAGE_SIZE),
    enabled: Boolean(token),
  });

  const deleteMutation = useMutation({
    mutationFn: (sourceId: string) => deleteSource(token, sourceId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["my_sources", userId] });
    },
  });

  const handleOpenSource = (source: Source) => {
    navigate(`/read/${source.id}`);
  };

  return (
    <main className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 py-8 pb-24 md:pb-8">
      <MySources
        sourceList={mySourcesQuery.data}
        loading={mySourcesQuery.isPending}
        error={toError(mySourcesQuery.error, "Failed to load your sources.")}
        onRetry={() => void mySourcesQuery.refetch()}
        onSelectSource={handleOpenSource}
        onDeleteSource={async (sourceId) => {
          await deleteMutation.mutateAsync(sourceId);
        }}
        onNavigateIngest={openIngestModal}
        offset={offset}
        onOffsetChange={setOffset}
        pageSize={PAGE_SIZE}
      />
    </main>
  );
}

export function GraphRoute() {
  const { session } = useAuth();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [teachingError, setTeachingError] = useState<string | null>(null);
  const [teachingLoading, setTeachingLoading] = useState(false);

  const token = session?.access_token ?? "";
  const rawStatus = searchParams.get("status");
  const initialStatusFilter: ConceptNodeStatus | "all" =
    rawStatus && VALID_GRAPH_STATUSES.has(rawStatus as ConceptNodeStatus)
      ? (rawStatus as ConceptNodeStatus)
      : "all";

  const handleStatusFilterChange = (nextStatus: ConceptNodeStatus | "all") => {
    setSearchParams(nextStatus === "all" ? {} : { status: nextStatus }, { replace: true });
  };

  const handleStartTeachingSource = async (sourceId: string) => {
    if (!token) return;
    setTeachingLoading(true);
    setTeachingError(null);
    try {
      const sessionDetail = await createSession(token, sourceId, { resumeActive: true });
      queryClient.setQueryData(["teaching_session", sessionDetail.id], sessionDetail);
      void queryClient.invalidateQueries({ queryKey: ["teaching_sessions"] });
      navigate(`/studio/${sessionDetail.id}`);
    } catch (err: unknown) {
      setTeachingError(err instanceof Error ? err.message : "Failed to start teaching session.");
    } finally {
      setTeachingLoading(false);
    }
  };

  return (
    <main className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 py-8 pb-24 md:pb-8">
      {teachingError && (
        <div
          role="alert"
          className="mb-4 flex items-center gap-2 p-3.5 bg-[var(--oil-sienna-wash)] border border-[var(--oil-sienna-border)] rounded-xl text-[var(--oil-sienna)] text-xs"
        >
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{teachingError}</span>
        </div>
      )}

      {teachingLoading && (
        <div className="mb-4 flex items-center gap-2 px-4 py-2 sketch-box text-xs text-[var(--oil-primary)] animate-pulse">
          <Loader2 className="w-3.5 h-3.5 animate-spin" />
          <span>Launching Teaching Studio...</span>
        </div>
      )}

      <KnowledgeGraphCanvas
        initialStatusFilter={initialStatusFilter}
        onStatusFilterChange={handleStatusFilterChange}
        onStartTeachingSource={(sourceId) => void handleStartTeachingSource(sourceId)}
        onNavigateCurated={() => navigate("/feed")}
      />
    </main>
  );
}

export function HistoryRoute() {
  const navigate = useNavigate();

  return (
    <main className="flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 py-8 pb-24 md:pb-8">
      <SessionHistory
        onSelectSession={(sess) => navigate(`/studio/${sess.id}`)}
        onBrowseFeed={() => navigate("/feed")}
      />
    </main>
  );
}

export function ReaderRoute() {
  const { sourceId } = useParams<{ sourceId: string }>();
  const { session } = useAuth();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const token = session?.access_token ?? "";

  const sourceQuery = useQuery({
    queryKey: ["source_detail", sourceId],
    queryFn: () => getSourceDetail(token, sourceId!),
    enabled: Boolean(token && sourceId),
  });

  const startSessionMutation = useMutation({
    mutationFn: (articleId: string) => createSession(token, articleId, { resumeActive: true }),
    onSuccess: (sessionDetail) => {
      queryClient.setQueryData(["teaching_session", sessionDetail.id], sessionDetail);
      void queryClient.invalidateQueries({ queryKey: ["teaching_sessions"] });
      navigate(`/studio/${sessionDetail.id}`);
    },
  });

  if (sourceQuery.isPending) {
    return (
      <main className="p-4 sm:p-6 lg:p-8 pb-24 md:pb-8">
        <div className="max-w-3xl mx-auto sketch-box p-12 flex items-center justify-center gap-2.5 text-sm text-[var(--ink-secondary)]">
          <Loader2 className="w-4 h-4 animate-spin text-[var(--oil-primary)]" />
          <span>Opening article in reader...</span>
        </div>
      </main>
    );
  }

  if (!sourceQuery.data) {
    const errMsg =
      sourceQuery.error instanceof Error
        ? sourceQuery.error.message
        : "Failed to load this source.";
    return (
      <main className="p-4 sm:p-6 lg:p-8 pb-24 md:pb-8">
        <div
          role="alert"
          className="max-w-3xl mx-auto sketch-box p-8 flex flex-col items-center text-center gap-4 border-[var(--oil-sienna-border)] bg-[var(--oil-sienna-wash)]"
        >
          <div className="flex items-center gap-2 text-[var(--oil-sienna)] font-display text-xl font-bold">
            <AlertCircle className="w-5 h-5 shrink-0" />
            <span>Failed to load article</span>
          </div>
          <p className="font-serif text-sm text-[var(--ink-secondary)] max-w-md">{errMsg}</p>
          <div className="flex items-center gap-3">
            <button type="button" onClick={() => navigate("/feed")} className="btn-ink text-xs">
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Back to Feed</span>
            </button>
            <button
              type="button"
              onClick={() => void sourceQuery.refetch()}
              className="btn-brush text-xs"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Retry</span>
            </button>
          </div>
        </div>
      </main>
    );
  }

  const handleStartTeaching = (article: CuratedSource | SourceDetail) => {
    startSessionMutation.mutate(article.id);
  };

  return (
    <main className="p-4 sm:p-6 lg:p-8 pb-24 md:pb-8">
      <div className="max-w-4xl mx-auto">
        <EditorialReader
          article={sourceQuery.data}
          onBack={() => navigate("/feed")}
          onStartTeaching={handleStartTeaching}
          startingSession={startSessionMutation.isPending}
          startError={startSessionMutation.error?.message ?? null}
        />
      </div>
    </main>
  );
}

export function StudioRoute() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const { session } = useAuth();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const { telemetry } = useOutletContext<ShellOutletContext>();
  const token = session?.access_token ?? "";

  const sessionQuery = useQuery({
    queryKey: ["teaching_session", sessionId],
    queryFn: () => getSession(token, sessionId!),
    enabled: Boolean(token && sessionId),
  });

  const invalidateVault = () => {
    void queryClient.invalidateQueries({ queryKey: ["vault_telemetry"] });
    void queryClient.invalidateQueries({ queryKey: ["knowledge_graph"] });
    void queryClient.invalidateQueries({ queryKey: ["teaching_sessions"] });
  };

  if (sessionQuery.isPending) {
    return (
      <main className="max-w-3xl w-full mx-auto px-4 sm:px-6 py-10 pb-24 md:pb-10">
        <div className="sketch-box p-12 flex items-center justify-center gap-2.5 text-sm text-[var(--ink-secondary)]">
          <Loader2 className="w-4 h-4 animate-spin text-[var(--oil-primary)]" />
          <span>Loading Teaching Studio...</span>
        </div>
      </main>
    );
  }

  if (!sessionQuery.data) {
    const errMsg =
      sessionQuery.error instanceof Error
        ? sessionQuery.error.message
        : "Failed to load teaching session.";
    return (
      <main className="max-w-3xl w-full mx-auto px-4 sm:px-6 py-10 pb-24 md:pb-10">
        <div
          role="alert"
          className="sketch-box p-8 flex flex-col items-center text-center gap-4 border-[var(--oil-sienna-border)] bg-[var(--oil-sienna-wash)]"
        >
          <div className="flex items-center gap-2 text-[var(--oil-sienna)] font-display text-xl font-bold">
            <AlertCircle className="w-5 h-5 shrink-0" />
            <span>Failed to load teaching session</span>
          </div>
          <p className="font-serif text-sm text-[var(--ink-secondary)] max-w-md">{errMsg}</p>
          <div className="flex items-center gap-3">
            <button type="button" onClick={() => navigate("/feed")} className="btn-ink text-xs">
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Back to Feed</span>
            </button>
            <button
              type="button"
              onClick={() => void sessionQuery.refetch()}
              className="btn-brush text-xs"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Retry</span>
            </button>
          </div>
        </div>
      </main>
    );
  }

  const loadedSession: TeachingSessionDetail = sessionQuery.data;

  return (
    <div className="pb-20 md:pb-0">
      <TeachingStudio
        initialSession={loadedSession}
        onBack={() => navigate(`/read/${loadedSession.source_id}`)}
        onViewInGraph={() => navigate("/graph")}
        onReReadSource={(sourceId) => navigate(`/read/${sourceId}`)}
        onSessionCreated={(newSession) => {
          queryClient.setQueryData(["teaching_session", newSession.id], newSession);
          navigate(`/studio/${newSession.id}`);
        }}
        vaultTelemetry={telemetry}
        onEvaluate={invalidateVault}
        onProfileRefresh={invalidateVault}
      />
    </div>
  );
}
