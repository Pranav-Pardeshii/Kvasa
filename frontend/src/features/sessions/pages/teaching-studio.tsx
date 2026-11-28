import { useEffect, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  Loader2,
  Scale,
  ShieldCheck,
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
    initialSession.ready_to_verify ?? false,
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

  useEffect(() => {
    setSessionData(initialSession);
    setTurns(initialSession.turns ?? []);
    setStage(initialSession.comprehension_stage ?? "confused");
    setCoveredPillarsCount(initialSession.covered_pillars_count ?? 0);
    setTotalPillars(initialSession.total_pillars ?? 0);
    setReadyToVerify(initialSession.ready_to_verify ?? false);
    setCanContinueInSession(initialSession.can_continue_in_session ?? true);
    setMissingTopicHooks(initialSession.missing_topic_hooks ?? []);
    setFlaggedTension(initialSession.flagged_tension ?? null);
    setIsGenerating(false);
    setIsEvaluating(false);
    setIsNudging(false);
    setShowPreFlightModal(false);
    setTurnError(null);

    const completed = toCompletedEvaluation(initialSession, vaultTelemetry);
    setEvaluation(completed);
    setShowScorecard(Boolean(completed));
  }, [initialSession, vaultTelemetry]);

  const userTurnCount = turns.filter((t) => t.role === "user").length;

  const handleSendText = async (content: string) => {
    if (!token) {
      setTurnError("You must be logged in to teach.");
      return;
    }
    setTurnError(null);
    setIsGenerating(true);

    try {
      const exchange = await submitTurn(token, sessionData.id, content);
      setTurns((prev) => [...prev, exchange.user_turn, exchange.student_turn]);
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
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to submit explanation.";
      setTurnError(msg);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleSendVoice = async (audioBlob: Blob) => {
    if (!token) {
      setTurnError("You must be logged in to teach.");
      return;
    }
    setTurnError(null);
    setIsGenerating(true);

    try {
      const exchange = await submitVoiceTurn(token, sessionData.id, audioBlob);
      setTurns((prev) => [...prev, exchange.user_turn, exchange.student_turn]);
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
    } catch (err: unknown) {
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
      setEvaluation(evalResult);
      setShowScorecard(true);
      onProfileRefresh?.();
      onEvaluate?.({
        ...sessionData,
        status: "completed",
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
      });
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

  const handleRetry = async () => {
    if (!token) return;
    setTurnError(null);
    setEvaluation(null);
    setShowScorecard(false);
    setIsGenerating(true);

    try {
      const newSession = await createSession(token, sessionData.source_id);
      onProfileRefresh?.();
      setSessionData(newSession);
      setTurns(newSession.turns ?? []);
      setStage(newSession.comprehension_stage ?? "confused");
      setCoveredPillarsCount(newSession.covered_pillars_count ?? 0);
      setTotalPillars(newSession.total_pillars ?? 0);
      setReadyToVerify(newSession.ready_to_verify ?? false);
      setCanContinueInSession(newSession.can_continue_in_session ?? true);
      setMissingTopicHooks(newSession.missing_topic_hooks ?? []);
      setFlaggedTension(newSession.flagged_tension ?? null);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to start new session.";
      setTurnError(msg);
    } finally {
      setIsGenerating(false);
    }
  };

  if (evaluation && showScorecard) {
    return (
      <main className="min-h-screen bg-[#09090B] text-[#FAFAFA] px-6 py-8">
        <EvaluationScorecard
          evaluation={evaluation}
          onRetry={() => void handleRetry()}
          onBackToFeed={onBack}
          onViewInGraph={onViewInGraph}
          onViewTranscript={() => setShowScorecard(false)}
          onReReadSource={onReReadSource}
        />
      </main>
    );
  }

  return (
    <div className="min-h-screen bg-[#09090B] text-[#FAFAFA] flex flex-col font-sans">
      {/* 1. Top Lesson Bar */}
      <header className="sticky top-0 z-20 bg-[#09090B]/90 backdrop-blur-md border-b border-[#27272A] px-6 py-3.5">
        <div className="max-w-3xl mx-auto flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0 flex-1">
            <button
              type="button"
              onClick={onBack}
              className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-[#121215] border border-[#27272A] hover:bg-[#18181B] text-[#FAFAFA] rounded-xl transition-colors shrink-0"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span className="sm:hidden">Back</span>
              <span className="hidden sm:inline">Back to Reader</span>
            </button>

            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2 min-w-0">
                <span className="px-2 py-0.5 text-[10px] font-mono uppercase tracking-wider bg-[#18181B] text-[#10B981] border border-[#27272A] rounded shrink-0">
                  {sessionData.domain}
                </span>
                <h2 className="text-sm font-semibold text-[#FAFAFA] truncate">
                  {sessionData.source_title}
                </h2>
              </div>
              <div className="items-center gap-1.5 mt-0.5 text-[11px] text-[#71717A] hidden sm:flex">
                <ShieldCheck className="w-3 h-3 text-[#10B981]" />
                <span>Epistemically Isolated Student AI (Zero Prior Knowledge)</span>
              </div>
            </div>
          </div>

          {evaluation ? (
            <button
              type="button"
              onClick={() => setShowScorecard(true)}
              className="flex items-center gap-2 px-4 py-2 text-xs font-semibold bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl shadow-md transition-all active:scale-[0.98] shrink-0"
            >
              <Scale className="w-3.5 h-3.5" />
              <span>Epistemic Debrief</span>
            </button>
          ) : (
            <button
              type="button"
              onClick={handleFinishVerifyClick}
              disabled={userTurnCount === 0 || isEvaluating}
              title={
                userTurnCount === 0
                  ? "Submit at least 1 explanation to verify"
                  : "Finish teaching and verify your mental model"
              }
              className={`flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-xl shadow-md transition-all active:scale-[0.98] shrink-0 ${
                userTurnCount === 0
                  ? "bg-[#18181B] text-[#71717A] border border-[#27272A] cursor-not-allowed opacity-60"
                  : "bg-[#10B981] hover:bg-[#059669] text-[#09090B]"
              }`}
            >
              {isEvaluating ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>Verifying...</span>
                </>
              ) : (
                <>
                  <Scale className="w-3.5 h-3.5" />
                  <span>Finish & Verify</span>
                </>
              )}
            </button>
          )}
        </div>
      </header>

      {/* 2. Blind Progress Strip */}
      <div className="max-w-3xl w-full mx-auto px-6 pt-4">
        <StudentBrainMeter
          stage={stage}
          coveredPillarsCount={coveredPillarsCount}
          totalPillars={totalPillars}
          readyToVerify={readyToVerify}
          onEvaluateClick={handleFinishVerifyClick}
        />
      </div>

      {/* Error Banner */}
      {turnError && (
        <div className="max-w-3xl w-full mx-auto px-6 pt-3">
          <div
            className="flex items-center gap-2 p-3 bg-rose-950/40 border border-rose-800 rounded-xl text-rose-300 text-xs"
            role="alert"
          >
            <AlertCircle className="w-4 h-4 shrink-0 text-rose-400" />
            <span>{turnError}</span>
          </div>
        </div>
      )}

      {/* 3. Main Dialogue Stream */}
      <main className="flex-1 max-w-3xl w-full mx-auto px-6 py-6 flex flex-col justify-between gap-6">
        <ChatDialogue turns={turns} isGenerating={isGenerating} />

        {sessionData.status === "completed" ? (
          <div className="p-4 bg-[#121215] border border-[#27272A] rounded-2xl flex flex-col sm:flex-row items-center justify-between gap-3 text-center sm:text-left">
            <span className="text-xs text-[#A1A1AA]">
              This session is locked. Review the dialogue above or inspect your epistemic debrief.
            </span>
            {evaluation && (
              <button
                type="button"
                onClick={() => setShowScorecard(true)}
                className="flex items-center gap-1.5 px-3.5 py-2 bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl text-xs font-semibold shrink-0 transition-colors active:scale-[0.98]"
              >
                <Scale className="w-3.5 h-3.5" />
                <span>View Debrief</span>
              </button>
            )}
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
      {showPreFlightModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-[#09090B]/80 backdrop-blur-sm"
          role="dialog"
          aria-modal="true"
          aria-labelledby="preflight-modal-title"
        >
          <div className="w-full max-w-md bg-[#121215] border border-[#27272A] rounded-2xl p-6 shadow-2xl space-y-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 id="preflight-modal-title" className="text-lg font-bold text-[#FAFAFA]">
                  Pre-Flight Check
                </h3>
                <p className="text-xs text-[#A1A1AA] mt-1">
                  <span className="font-mono font-semibold text-[#FAFAFA]">
                    {coveredPillarsCount} of {totalPillars}
                  </span>{" "}
                  mechanisms solid so far.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setShowPreFlightModal(false)}
                aria-label="Close Pre-Flight Check"
                className="p-1 text-[#A1A1AA] hover:text-[#FAFAFA] hover:bg-[#18181B] rounded-lg transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {missingTopicHooks.length > 0 && (
              <div className="space-y-2">
                <span className="text-xs font-medium text-[#A1A1AA] block">
                  Areas still unaddressed
                </span>
                <ul className="space-y-1.5">
                  {missingTopicHooks.map((hook, idx) => (
                    <li
                      key={`${hook}-${idx}`}
                      className="flex items-center gap-2 text-xs text-[#FAFAFA] bg-[#18181B] border border-[#27272A] px-3 py-2 rounded-xl"
                    >
                      <span className="w-1.5 h-1.5 rounded-full bg-[#F59E0B] shrink-0" />
                      <span>{hook}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {flaggedTension && (
              <div className="flex items-start gap-2.5 p-3 bg-[#F59E0B]/10 border border-[#F59E0B]/30 rounded-xl text-xs text-[#F59E0B]">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{flaggedTension}</span>
              </div>
            )}

            <div className="flex flex-col sm:flex-row gap-2.5 pt-2">
              <button
                type="button"
                disabled={isNudging}
                onClick={() => void handleKeepTeaching()}
                className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl text-xs font-semibold shadow transition-all active:scale-[0.98] disabled:opacity-60"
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
                className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 bg-[#18181B] hover:bg-[#27272A] border border-[#27272A] text-[#FAFAFA] rounded-xl text-xs font-medium transition-colors active:scale-[0.98]"
              >
                <span>End Session & Reveal Debrief</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
