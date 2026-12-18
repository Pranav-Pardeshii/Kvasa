import { useCallback, useEffect, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { motion } from "motion/react";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  Loader2,
  Plus,
  Scale,
  Sparkles,
  X,
} from "lucide-react";

import { useAuth } from "../../auth/auth-provider";
import {
  createSession,
  evaluateSession,
  nudgeSession,
  submitTurn,
  submitVoiceTurn,
  type ComprehensionStageType,
  type SessionEvaluationResponse,
  type SessionTurn,
  type TeachingSessionDetail,
  type VaultTelemetryResponse,
} from "../api/sessions-api";
import { ChatDialogue } from "../components/chat-dialogue";
import { EvaluationScorecard } from "../components/evaluation-scorecard";
import { StudentBrainMeter } from "../components/student-brain-meter";
import { StudioInput } from "../components/studio-input";

interface TeachingStudioProps {
  initialSession: TeachingSessionDetail;
  onBack: () => void;
  onEvaluate?: (session: TeachingSessionDetail) => void;
  onProfileRefresh?: () => void;
  onSessionCreated?: (session: TeachingSessionDetail) => void;
  onViewInGraph?: () => void;
  onReReadSource?: (sourceId: string) => void;
  vaultTelemetry?: VaultTelemetryResponse;
}

const EMPTY_TELEMETRY: VaultTelemetryResponse = {
  owner_subject: "",
  grounded_count: 0,
  synthesized_count: 0,
  forming_count: 0,
  misaligned_count: 0,
  total_synapses: 0,
  sessions_completed: 0,
};

function toCompletedEvaluation(
  session: TeachingSessionDetail,
  telemetry?: VaultTelemetryResponse,
): SessionEvaluationResponse | null {
  if (session.status !== "completed" || !session.node_status) {
    return null;
  }
  return {
    session_id: session.id,
    source_id: session.source_id,
    status: "completed",
    node_status: session.node_status,
    grounded: session.node_status === "grounded" || session.node_status === "synthesized",
    misconception_caught: session.misconception_caught ?? null,
    unresolved_jargon: session.unresolved_jargon ?? [],
    stress_test_passed: session.stress_test_passed ?? false,
    debrief_summary: session.debrief_summary ?? "",
    evaluated_at: session.evaluated_at ?? session.updated_at,
    covered_pillars_count: session.covered_pillars_count ?? 0,
    total_pillars: session.total_pillars ?? 0,
    newly_verified_pillars_count: 0,
    pillar_verdicts: session.pillar_verdicts ?? [],
    referenced_prior_node_ids: session.referenced_prior_node_ids ?? [],
    vault_telemetry: telemetry ?? EMPTY_TELEMETRY,
  };
}

export function TeachingStudio({
  initialSession,
  onBack,
  onEvaluate,
  onProfileRefresh,
  onSessionCreated,
  onViewInGraph,
  onReReadSource,
  vaultTelemetry,
}: TeachingStudioProps) {
  const { session: authSession } = useAuth();
  const token = authSession?.access_token ?? "";

  const [sessionData, setSessionData] = useState<TeachingSessionDetail>(initialSession);
  const [turns, setTurns] = useState<SessionTurn[]>(initialSession.turns ?? []);
  const [stage, setStage] = useState<ComprehensionStageType>(
    initialSession.comprehension_stage ?? "confused",
  );
  const [coveredPillarsCount, setCoveredPillarsCount] = useState<number>(
    initialSession.covered_pillars_count ?? 0,
  );
  const [totalPillars, setTotalPillars] = useState<number>(initialSession.total_pillars ?? 0);
  const [readyToVerify, setReadyToVerify] = useState<boolean>(
    initialSession.status === "completed" ? false : (initialSession.ready_to_verify ?? false),
  );
  const [canContinueInSession, setCanContinueInSession] = useState<boolean>(
    initialSession.can_continue_in_session ?? true,
  );
  const [missingTopicHooks, setMissingTopicHooks] = useState<string[]>(
    initialSession.missing_topic_hooks ?? [],
  );
  const [flaggedTension, setFlaggedTension] = useState<string | null>(
    initialSession.flagged_tension ?? null,
  );

  const [isGenerating, setIsGenerating] = useState(false);
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [isNudging, setIsNudging] = useState(false);
  const [showPreFlightModal, setShowPreFlightModal] = useState(false);
  const [turnError, setTurnError] = useState<string | null>(null);

  const initialCompleted = toCompletedEvaluation(initialSession, vaultTelemetry);
  const [evaluation, setEvaluation] = useState<SessionEvaluationResponse | null>(initialCompleted);
  const [showScorecard, setShowScorecard] = useState<boolean>(Boolean(initialCompleted));

  const applySessionDetail = useCallback((nextSession: TeachingSessionDetail) => {
    setSessionData(nextSession);
    setTurns(nextSession.turns ?? []);
    setStage(nextSession.comprehension_stage ?? "confused");
    setCoveredPillarsCount(nextSession.covered_pillars_count ?? 0);
    setTotalPillars(nextSession.total_pillars ?? 0);
    setReadyToVerify(
      nextSession.status === "completed" ? false : (nextSession.ready_to_verify ?? false),
    );
    setCanContinueInSession(nextSession.can_continue_in_session ?? true);
    setMissingTopicHooks(nextSession.missing_topic_hooks ?? []);
    setFlaggedTension(nextSession.flagged_tension ?? null);
  }, []);

  useEffect(() => {
    applySessionDetail(initialSession);
    setIsGenerating(false);
    setIsEvaluating(false);
    setIsNudging(false);
    setShowPreFlightModal(false);
    setTurnError(null);

    const completed = toCompletedEvaluation(initialSession, vaultTelemetry);
    setEvaluation(completed);
    setShowScorecard(Boolean(completed));
    // Only reset studio state when switching to a different session ID;
    // vaultTelemetry updates are synced separately below without wiping live turns.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialSession.id, applySessionDetail]);

  useEffect(() => {
    if (!vaultTelemetry) return;
    setEvaluation((prev) => (prev ? { ...prev, vault_telemetry: vaultTelemetry } : prev));
  }, [vaultTelemetry]);

  const userTurnCount = turns.filter(
    (t) => t.role === "user" && !t.id.startsWith("optimistic-"),
  ).length;

  const applyExchange = (
    exchange: Awaited<ReturnType<typeof submitTurn>>,
    optimisticId: string,
  ) => {
    setTurns((prev) => [
      ...prev.filter((t) => t.id !== optimisticId),
      exchange.user_turn,
      exchange.student_turn,
    ]);
    setStage(exchange.comprehension_stage);
    setCoveredPillarsCount(exchange.covered_pillars_count);
    setTotalPillars(exchange.total_pillars);
    setReadyToVerify(exchange.ready_to_verify);
    setCanContinueInSession(exchange.can_continue_in_session);
    setMissingTopicHooks(exchange.missing_topic_hooks ?? []);
    setFlaggedTension(exchange.flagged_tension ?? null);
    setSessionData((prev) => ({
      ...prev,
      comprehension_stage: exchange.comprehension_stage,
      covered_pillars_count: exchange.covered_pillars_count,
      total_pillars: exchange.total_pillars,
      ready_to_verify: exchange.ready_to_verify,
      can_continue_in_session: exchange.can_continue_in_session,
      missing_topic_hooks: exchange.missing_topic_hooks ?? [],
      flagged_tension: exchange.flagged_tension ?? null,
    }));
  };

  const handleSendText = async (content: string) => {
    if (!token) {
      const msg = "You must be logged in to teach.";
      setTurnError(msg);
      throw new Error(msg);
    }
    const optimisticId = `optimistic-user-${Date.now()}`;
    const optimisticTurn: SessionTurn = {
      id: optimisticId,
      role: "user",
      content,
      flagged_jargon: [],
      input_mode: "text",
      turn_order: turns.length + 1,
      created_at: new Date().toISOString(),
    };
    setTurnError(null);
    setTurns((prev) => [...prev, optimisticTurn]);
    setIsGenerating(true);

    try {
      const exchange = await submitTurn(token, sessionData.id, content);
      applyExchange(exchange, optimisticId);
    } catch (err: unknown) {
      setTurns((prev) => prev.filter((t) => t.id !== optimisticId));
      const msg = err instanceof Error ? err.message : "Failed to submit explanation.";
      setTurnError(msg);
      throw err;
    } finally {
      setIsGenerating(false);
    }
  };

  const handleSendVoice = async (audioBlob: Blob) => {
    if (!token) {
      setTurnError("You must be logged in to teach.");
      return;
    }
    const optimisticId = `optimistic-user-${Date.now()}`;
    const optimisticTurn: SessionTurn = {
      id: optimisticId,
      role: "user",
      content: "Transcribing voice explanation...",
      flagged_jargon: [],
      input_mode: "voice",
      turn_order: turns.length + 1,
      created_at: new Date().toISOString(),
    };
    setTurnError(null);
    setTurns((prev) => [...prev, optimisticTurn]);
    setIsGenerating(true);

    try {
      const exchange = await submitVoiceTurn(token, sessionData.id, audioBlob);
      applyExchange(exchange, optimisticId);
    } catch (err: unknown) {
      setTurns((prev) => prev.filter((t) => t.id !== optimisticId));
      const msg = err instanceof Error ? err.message : "Failed to submit voice recording.";
      setTurnError(msg);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleEvaluate = async () => {
    if (!token || userTurnCount === 0 || isEvaluating) {
      return;
    }
    setShowPreFlightModal(false);
    setIsEvaluating(true);
    setTurnError(null);

    try {
      const evalResult = await evaluateSession(token, sessionData.id);
      const completedSession: TeachingSessionDetail = {
        ...sessionData,
        status: "completed",
        ready_to_verify: false,
        node_status: evalResult.node_status,
        misconception_caught: evalResult.misconception_caught,
        unresolved_jargon: evalResult.unresolved_jargon,
        stress_test_passed: evalResult.stress_test_passed,
        debrief_summary: evalResult.debrief_summary,
        evaluated_at: evalResult.evaluated_at,
        covered_pillars_count: evalResult.covered_pillars_count,
        total_pillars: evalResult.total_pillars,
        pillar_verdicts: evalResult.pillar_verdicts,
        referenced_prior_node_ids: evalResult.referenced_prior_node_ids,
      };
      setSessionData(completedSession);
      setReadyToVerify(false);
      setCoveredPillarsCount(evalResult.covered_pillars_count);
      setTotalPillars(evalResult.total_pillars);
      setEvaluation(evalResult);
      setShowScorecard(true);
      onProfileRefresh?.();
      onEvaluate?.(completedSession);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Verification failed.";
      setTurnError(msg);
    } finally {
      setIsEvaluating(false);
    }
  };

  const handleFinishVerifyClick = () => {
    if (userTurnCount === 0 || isEvaluating) {
      return;
    }
    // If readyToVerify or turn budget exhausted, lock and verify immediately
    if (readyToVerify || !canContinueInSession) {
      void handleEvaluate();
      return;
    }
    // Otherwise open zero-spoiler Pre-Flight Checkpoint Modal instantly (0 extra API calls)
    setShowPreFlightModal(true);
  };

  const handleKeepTeaching = async () => {
    if (!token || isNudging) return;
    setIsNudging(true);
    setTurnError(null);

    try {
      const nudge = await nudgeSession(token, sessionData.id);
      setTurns((prev) => [...prev, nudge.student_turn]);
      setReadyToVerify(nudge.ready_to_verify);
      setMissingTopicHooks(nudge.missing_topic_hooks ?? []);
      setFlaggedTension(nudge.flagged_tension ?? null);
      setCanContinueInSession(nudge.can_continue_in_session);
      setShowPreFlightModal(false);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to prompt next gap.";
      setTurnError(msg);
      setShowPreFlightModal(false);
    } finally {
      setIsNudging(false);
    }
  };

  const startFreshSession = async () => {
    if (!token || isGenerating || isEvaluating || isNudging) return;
    setTurnError(null);
    setEvaluation(null);
    setShowScorecard(false);
    setShowPreFlightModal(false);
    setIsGenerating(true);

    try {
      const newSession = await createSession(token, sessionData.source_id, {
        resumeActive: false,
      });
      onProfileRefresh?.();
      applySessionDetail(newSession);
      onSessionCreated?.(newSession);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to start new session.";
      setTurnError(msg);
    } finally {
      setIsGenerating(false);
    }
  };

  if (evaluation && showScorecard) {
    return (
      <main className="min-h-[calc(100vh-62px)] text-[var(--ink-primary)] px-4 sm:px-6 py-8">
        <EvaluationScorecard
          evaluation={evaluation}
          onRetry={() => void startFreshSession()}
          onBackToFeed={onBack}
          onViewInGraph={onViewInGraph}
          onViewTranscript={() => setShowScorecard(false)}
          onReReadSource={onReReadSource}
        />
      </main>
    );
  }

  return (
    <div className="min-h-[calc(100vh-62px)] text-[var(--ink-primary)] flex flex-col font-sans">
      {/* 1. Opaque Sketchbook Studio Header (widened with pinned progress strip) */}
      <header className="sticky top-[62px] z-30 bg-[var(--surface-card)] border-b-[1.5px] border-[var(--border-hairline)] shadow-[var(--sketch-shadow)] px-4 sm:px-6 pt-2.5 sm:pt-3 pb-1">
        <div className="max-w-4xl mx-auto">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2.5 sm:gap-3">
            <div className="flex items-center gap-2.5 sm:gap-3 min-w-0 sm:flex-1">
              <button
                type="button"
                onClick={onBack}
                aria-label="Back to Reader"
                className="btn-ink text-xs py-1.5 px-3 shrink-0"
              >
                <ArrowLeft className="w-3.5 h-3.5" />
                <span>Reader</span>
              </button>

              <h2 className="font-display text-lg sm:text-2xl font-bold text-[var(--ink-primary)] truncate min-w-0">
                {sessionData.source_title}
              </h2>
            </div>

            {evaluation ? (
              <button
                type="button"
                onClick={() => setShowScorecard(true)}
                className="btn-brush text-sm py-1.5 px-4 shrink-0 self-end sm:self-auto"
              >
                <Scale className="w-3.5 h-3.5" />
                <span>Epistemic Debrief</span>
              </button>
            ) : (
              <div className="flex items-center justify-end gap-2 shrink-0">
                <button
                  type="button"
                  onClick={() => void startFreshSession()}
                  disabled={userTurnCount === 0 || isGenerating || isEvaluating || isNudging}
                  title={
                    userTurnCount === 0
                      ? "Submit at least 1 explanation before starting a fresh chat"
                      : "Start a fresh teaching attempt for this topic"
                  }
                  className="btn-ink text-sm py-1.5 px-3"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>New Chat</span>
                </button>

                <button
                  type="button"
                  onClick={handleFinishVerifyClick}
                  disabled={userTurnCount === 0 || isEvaluating}
                  title={
                    userTurnCount === 0
                      ? "Submit at least 1 explanation to verify"
                      : "Finish teaching and verify your mental model"
                  }
                  className="btn-brush text-sm py-1.5 px-4 shrink-0"
                >
                  {isEvaluating ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      <span>Verifying...</span>
                    </>
                  ) : (
                    <>
                      <Scale className="w-3.5 h-3.5" />
                      <span>Finish &amp; Verify</span>
                    </>
                  )}
                </button>
              </div>
            )}
          </div>

          {/* 2. Compact Blind Progress Strip pinned inside sticky header */}
          <div className="mt-2.5 border-t border-dashed border-[var(--border-faint)]">
            <StudentBrainMeter
              compact
              stage={stage}
              coveredPillarsCount={coveredPillarsCount}
              totalPillars={totalPillars}
              readyToVerify={readyToVerify}
              sessionStatus={sessionData.status}
              nodeStatus={evaluation?.node_status ?? sessionData.node_status}
              onEvaluateClick={handleFinishVerifyClick}
            />
          </div>
        </div>
      </header>

      {/* Error Banner */}
      {turnError && (
        <div className="max-w-3xl w-full mx-auto px-4 sm:px-6 pt-4">
          <div
            className="flex items-center gap-2 p-3 bg-[var(--oil-sienna-wash)] border border-[var(--oil-sienna-border)] rounded-xl text-[var(--oil-sienna)] text-xs"
            role="alert"
          >
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{turnError}</span>
          </div>
        </div>
      )}

      {/* 3. Main Dialogue Stream */}
      <main className="flex-1 max-w-3xl w-full mx-auto px-4 sm:px-6 pt-6 pb-6 flex flex-col justify-between gap-6">
        <ChatDialogue key={sessionData.id} turns={turns} isGenerating={isGenerating} />

        {sessionData.status === "completed" ? (
          <div className="sketch-box p-4 flex flex-col sm:flex-row items-center justify-between gap-3 text-center sm:text-left">
            <span className="font-serif text-sm text-[var(--ink-secondary)]">
              This session is locked. Review the dialogue above or inspect your epistemic debrief.
            </span>
            {evaluation && (
              <button
                type="button"
                onClick={() => setShowScorecard(true)}
                className="btn-brush text-sm py-1.5 px-4 shrink-0"
              >
                <Scale className="w-3.5 h-3.5" />
                <span>View Debrief</span>
              </button>
            )}
          </div>
        ) : !canContinueInSession ? (
          <div
            role="status"
            className="sketch-box p-4 flex flex-col sm:flex-row items-center justify-between gap-3 text-center sm:text-left border-[var(--oil-ochre-border)] bg-[var(--oil-ochre-wash)]"
          >
            <span className="font-serif text-sm text-[var(--ink-primary)]">
              Turn budget reached — click Finish &amp; Verify to lock your session and view your
              debrief.
            </span>
            <button
              type="button"
              onClick={handleFinishVerifyClick}
              disabled={userTurnCount === 0 || isEvaluating}
              className="btn-brush text-sm py-1.5 px-4 shrink-0 disabled:opacity-60"
            >
              {isEvaluating ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>Verifying...</span>
                </>
              ) : (
                <>
                  <Scale className="w-3.5 h-3.5" />
                  <span>Finish &amp; Verify</span>
                </>
              )}
            </button>
          </div>
        ) : (
          <StudioInput
            busy={isGenerating || isEvaluating || isNudging}
            onSendText={handleSendText}
            onSendVoice={handleSendVoice}
          />
        )}
      </main>

      {/* 4. Zero-Spoiler Pre-Flight Checkpoint Modal */}
      <Dialog.Root open={showPreFlightModal} onOpenChange={setShowPreFlightModal}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-50 bg-[var(--backdrop)] backdrop-blur-xs" />
          <Dialog.Content
            asChild
            aria-labelledby="preflight-modal-title"
            className="fixed left-1/2 top-1/2 z-50 w-[calc(100%-2rem)] max-w-md -translate-x-1/2 -translate-y-1/2 focus:outline-none"
          >
            <motion.div
              initial={{ opacity: 0, y: 12, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              transition={{ duration: 0.18, ease: "easeOut" }}
              className="sketch-box p-6 space-y-5 text-[var(--ink-primary)]"
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <Dialog.Title
                    id="preflight-modal-title"
                    className="font-display text-xl font-bold text-[var(--ink-primary)]"
                  >
                    Pre-Flight Check
                  </Dialog.Title>
                  <Dialog.Description className="text-xs text-[var(--ink-secondary)] mt-1">
                    <span className="font-mono font-semibold text-[var(--ink-primary)]">
                      {coveredPillarsCount} of {totalPillars}
                    </span>{" "}
                    mechanisms solid so far.
                  </Dialog.Description>
                </div>
                <Dialog.Close asChild>
                  <button
                    type="button"
                    aria-label="Close Pre-Flight Check"
                    className="p-1 text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] hover:bg-[var(--surface-hover)] rounded-lg transition-colors"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </Dialog.Close>
              </div>

              {missingTopicHooks.length > 0 && (
                <div className="space-y-2">
                  <span className="text-xs font-medium text-[var(--ink-secondary)] block">
                    Areas still unaddressed
                  </span>
                  <ul className="space-y-1.5">
                    {missingTopicHooks.map((hook, idx) => (
                      <li
                        key={`${hook}-${idx}`}
                        className="flex items-center gap-2 text-xs text-[var(--ink-primary)] bg-[var(--surface-well)] border border-[var(--border-hairline)] px-3 py-2 rounded-xl"
                      >
                        <span className="w-1.5 h-1.5 rounded-full bg-[var(--oil-ochre)] shrink-0" />
                        <span>{hook}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {flaggedTension && (
                <div className="flex items-start gap-2.5 p-3 bg-[var(--oil-ochre-wash)] border border-[var(--oil-ochre-border)] rounded-xl text-xs text-[var(--oil-ochre)]">
                  <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{flaggedTension}</span>
                </div>
              )}

              <div className="flex flex-col sm:flex-row gap-2.5 pt-2">
                <button
                  type="button"
                  disabled={isNudging}
                  onClick={() => void handleKeepTeaching()}
                  className="flex-1 btn-brush flex items-center justify-center gap-2 px-4 py-2.5 text-xs font-semibold disabled:opacity-60"
                >
                  {isNudging ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <Sparkles className="w-3.5 h-3.5" />
                  )}
                  <span>Keep Teaching</span>
                </button>
                <button
                  type="button"
                  disabled={isNudging || isEvaluating}
                  onClick={() => void handleEvaluate()}
                  className="flex-1 btn-ink flex items-center justify-center gap-2 px-4 py-2.5 text-xs font-medium"
                >
                  <span>End Session & Reveal Debrief</span>
                </button>
              </div>
            </motion.div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
