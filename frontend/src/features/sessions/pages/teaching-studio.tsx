import { useEffect, useState } from "react";
import { AlertCircle, ArrowLeft, Loader2, Scale, ShieldCheck } from "lucide-react";

import { useAuth } from "../../auth/auth-provider";
import {
  createSession,
  evaluateSession,
  submitTurn,
  submitVoiceTurn,
  type ComprehensionStageType,
  type SessionEvaluationResponse,
  type SessionTurn,
  type TeachingSessionDetail,
  type UserProfileResponse,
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
  userProfile?: UserProfileResponse;
}

export function TeachingStudio({
  initialSession,
  onBack,
  onEvaluate,
  onProfileRefresh,
  onViewInGraph,
  userProfile,
}: TeachingStudioProps) {
  const { session: authSession } = useAuth();
  const token = authSession?.access_token ?? "";

  const completedEvaluation: SessionEvaluationResponse | null =
    initialSession.status === "completed" && initialSession.overall_score !== null
      ? {
          session_id: initialSession.id,
          source_id: initialSession.source_id,
          status: "completed",
          mastered: (initialSession.overall_score ?? 0) >= 70,
          accuracy_score: initialSession.accuracy_score ?? 0,
          clarity_score: initialSession.clarity_score ?? 0,
          jargon_simplicity_score: initialSession.jargon_simplicity_score ?? 0,
          completeness_score: initialSession.completeness_score ?? 0,
          overall_score: initialSession.overall_score ?? 0,
          covered_points: initialSession.covered_points ?? [],
          missed_points: initialSession.missed_points ?? [],
          feedback_summary: initialSession.feedback_summary ?? "",
          xp_awarded: initialSession.xp_awarded ?? 0,
          evaluated_at: initialSession.evaluated_at ?? initialSession.updated_at,
          covered_pillars_count: initialSession.covered_pillars_count ?? 0,
          total_pillars: initialSession.total_pillars ?? 0,
          newly_mastered_pillars_count: 0,
          pillar_verdicts: initialSession.pillar_verdicts ?? [],
          user_profile: userProfile ?? {
            owner_subject: "",
            xp: 0,
            student_level: 1,
            streak_days: 1,
            sessions_completed: 0,
            concepts_mastered: 0,
            xp_to_next_level: 250,
          },
        }
      : null;

  const [sessionData, setSessionData] = useState<TeachingSessionDetail>(initialSession);
  const [turns, setTurns] = useState<SessionTurn[]>(initialSession.turns ?? []);
  const [stage, setStage] = useState<ComprehensionStageType>(
    initialSession.comprehension_stage ?? "confused",
  );
  const [coveredPillarsCount, setCoveredPillarsCount] = useState<number>(
    initialSession.covered_pillars_count ?? 0,
  );
  const [totalPillars, setTotalPillars] = useState<number>(initialSession.total_pillars ?? 0);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [turnError, setTurnError] = useState<string | null>(null);
  const [evaluation, setEvaluation] = useState<SessionEvaluationResponse | null>(
    completedEvaluation,
  );
  const [showScorecard, setShowScorecard] = useState<boolean>(Boolean(completedEvaluation));

  useEffect(() => {
    setSessionData(initialSession);
    setTurns(initialSession.turns ?? []);
    setStage(initialSession.comprehension_stage ?? "confused");
    setCoveredPillarsCount(initialSession.covered_pillars_count ?? 0);
    setTotalPillars(initialSession.total_pillars ?? 0);
    setIsGenerating(false);
    setIsEvaluating(false);
    setTurnError(null);

    const completed =
      initialSession.status === "completed" && initialSession.overall_score !== null
        ? {
            session_id: initialSession.id,
            source_id: initialSession.source_id,
            status: "completed",
            mastered: (initialSession.overall_score ?? 0) >= 70,
            accuracy_score: initialSession.accuracy_score ?? 0,
            clarity_score: initialSession.clarity_score ?? 0,
            jargon_simplicity_score: initialSession.jargon_simplicity_score ?? 0,
            completeness_score: initialSession.completeness_score ?? 0,
            overall_score: initialSession.overall_score ?? 0,
            covered_points: initialSession.covered_points ?? [],
            missed_points: initialSession.missed_points ?? [],
            feedback_summary: initialSession.feedback_summary ?? "",
            xp_awarded: initialSession.xp_awarded ?? 0,
            evaluated_at: initialSession.evaluated_at ?? initialSession.updated_at,
            covered_pillars_count: initialSession.covered_pillars_count ?? 0,
            total_pillars: initialSession.total_pillars ?? 0,
            newly_mastered_pillars_count: 0,
            pillar_verdicts: initialSession.pillar_verdicts ?? [],
            user_profile: userProfile ?? {
              owner_subject: "",
              xp: 0,
              student_level: 1,
              streak_days: 1,
              sessions_completed: 0,
              concepts_mastered: 0,
              xp_to_next_level: 250,
            },
          }
        : null;

    setEvaluation(completed);
    setShowScorecard(Boolean(completed));
  }, [initialSession.id]);

  const effectiveEvaluation: SessionEvaluationResponse | null = evaluation
    ? userProfile && evaluation.user_profile.owner_subject === ""
      ? { ...evaluation, user_profile: userProfile }
      : evaluation
    : null;

  const userTurns = turns.filter((t) => t.role === "user");
  const userTurnCount = userTurns.length;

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
      setSessionData((prev) => ({
        ...prev,
        comprehension_stage: exchange.comprehension_stage,
        covered_pillars_count: exchange.covered_pillars_count,
        total_pillars: exchange.total_pillars,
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
      setSessionData((prev) => ({
        ...prev,
        comprehension_stage: exchange.comprehension_stage,
        covered_pillars_count: exchange.covered_pillars_count,
        total_pillars: exchange.total_pillars,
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
        overall_score: evalResult.overall_score,
        accuracy_score: evalResult.accuracy_score,
        clarity_score: evalResult.clarity_score,
        jargon_simplicity_score: evalResult.jargon_simplicity_score,
        completeness_score: evalResult.completeness_score,
        covered_points: evalResult.covered_points,
        missed_points: evalResult.missed_points,
        feedback_summary: evalResult.feedback_summary,
        xp_awarded: evalResult.xp_awarded,
        evaluated_at: evalResult.evaluated_at,
        covered_pillars_count: evalResult.covered_pillars_count,
        total_pillars: evalResult.total_pillars,
        pillar_verdicts: evalResult.pillar_verdicts,
      });
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Evaluation failed.";
      setTurnError(msg);
    } finally {
      setIsEvaluating(false);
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
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to start new session.";
      setTurnError(msg);
    } finally {
      setIsGenerating(false);
    }
  };

  // If session is already evaluated and scorecard is requested, display Scorecard
  if (effectiveEvaluation && showScorecard) {
    return (
      <main className="min-h-screen bg-[#09090B] text-[#FAFAFA] px-6 py-8">
        <EvaluationScorecard
          evaluation={effectiveEvaluation}
          onRetry={() => void handleRetry()}
          onBackToFeed={onBack}
          onViewInGraph={onViewInGraph}
          onViewTranscript={() => setShowScorecard(false)}
        />
      </main>
    );
  }

  const isReady =
    stage === "ready_for_evaluation" || (totalPillars > 0 && coveredPillarsCount >= totalPillars);

  return (
    <div className="min-h-screen bg-[#09090B] text-[#FAFAFA] flex flex-col font-sans">
      {/* 1. Top Lesson Bar: Sticky full-width bar with max-w-3xl inner container */}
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
              <div className="flex items-center gap-1.5 mt-0.5 text-[11px] text-[#71717A] hidden sm:flex">
                <ShieldCheck className="w-3 h-3 text-[#10B981]" />
                <span>Epistemically Isolated Student AI (Zero Prior Knowledge)</span>
              </div>
            </div>
          </div>

          {/* Persistent Evaluate / Scorecard Action Button */}
          {effectiveEvaluation ? (
            <button
              type="button"
              onClick={() => setShowScorecard(true)}
              className="flex items-center gap-2 px-4 py-2 text-xs font-semibold bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl shadow-md transition-all active:scale-[0.98] shrink-0"
            >
              <Scale className="w-3.5 h-3.5" />
              <span>Scorecard ({effectiveEvaluation.overall_score}/100)</span>
            </button>
          ) : (
            <button
              type="button"
              onClick={() => void handleEvaluate()}
              disabled={userTurnCount === 0 || isEvaluating}
              title={
                userTurnCount === 0
                  ? "Submit at least 1 explanation to evaluate"
                  : "Evaluate this teaching session"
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
                  <span>Evaluating...</span>
                </>
              ) : (
                <>
                  <Scale className="w-3.5 h-3.5" />
                  <span>{isReady ? "Ready to Evaluate" : "Evaluate Session"}</span>
                </>
              )}
            </button>
          )}
        </div>
      </header>

      {/* 2. Compact Progress Strip */}
      <div className="max-w-3xl w-full mx-auto px-6 pt-4">
        <StudentBrainMeter
          stage={stage}
          coveredPillarsCount={coveredPillarsCount}
          totalPillars={totalPillars}
          onEvaluateClick={() => void handleEvaluate()}
        />
      </div>

      {/* Error Banner */}
      {turnError && (
        <div className="max-w-3xl w-full mx-auto px-6 pt-3">
          <div
            className="flex items-center gap-2 p-3 bg-rose-950/40 border border-rose-800 rounded-xl text-rose-300 text-xs font-mono"
            role="alert"
          >
            <AlertCircle className="w-4 h-4 shrink-0 text-rose-400" />
            <span>{turnError}</span>
          </div>
        </div>
      )}

      {/* 3. Main Lesson Stream: Unboxed central conversation sitting directly on canvas */}
      <main className="flex-1 max-w-3xl w-full mx-auto px-6 py-6 flex flex-col justify-between gap-6">
        <ChatDialogue turns={turns} isGenerating={isGenerating} />

        {/* Bottom Composer Dock or Completed Session Banner */}
        {sessionData.status === "completed" ? (
          <div className="p-4 bg-[#121215] border border-[#27272A] rounded-2xl flex flex-col sm:flex-row items-center justify-between gap-3 text-center sm:text-left">
            <span className="text-xs text-[#A1A1AA]">
              This session is completed. Review the dialogue above or inspect your evaluation
              scorecard.
            </span>
            {effectiveEvaluation && (
              <button
                type="button"
                onClick={() => setShowScorecard(true)}
                className="flex items-center gap-1.5 px-3.5 py-2 bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl text-xs font-semibold shrink-0 transition-colors active:scale-[0.98]"
              >
                <Scale className="w-3.5 h-3.5" />
                <span>View Scorecard</span>
              </button>
            )}
          </div>
        ) : (
          <StudioInput
            busy={isGenerating || isEvaluating}
            onSendText={handleSendText}
            onSendVoice={handleSendVoice}
          />
        )}
      </main>
    </div>
  );
}
