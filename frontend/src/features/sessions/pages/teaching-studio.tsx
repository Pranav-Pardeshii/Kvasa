import { useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  GraduationCap,
  Loader2,
  Mic,
  Scale,
  ShieldCheck,
  Type,
} from "lucide-react";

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
  const voiceTurnCount = userTurns.filter((t) => t.input_mode === "voice").length;
  const textTurnCount = userTurnCount - voiceTurnCount;

  // Collect all flagged jargon across all turns
  const allFlaggedJargon = Array.from(new Set(turns.flatMap((t) => t.flagged_jargon || [])));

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
      setSessionData((prev) => ({
        ...prev,
        comprehension_stage: exchange.comprehension_stage,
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
      setSessionData((prev) => ({
        ...prev,
        comprehension_stage: exchange.comprehension_stage,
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
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to start new session.";
      setTurnError(msg);
    } finally {
      setIsGenerating(false);
    }
  };

  // If session is already evaluated, display the Scorecard
  if (effectiveEvaluation && showScorecard) {
    return (
      <EvaluationScorecard
        evaluation={effectiveEvaluation}
        onRetry={() => void handleRetry()}
        onBackToFeed={onBack}
        onViewInGraph={onViewInGraph}
        onViewTranscript={() => setShowScorecard(false)}
      />
    );
  }

  const isReady = stage === "ready_for_evaluation";

  return (
    <div className="space-y-6">
      {/* Top Studio Header Bar */}
      <header className="flex flex-wrap items-center justify-between gap-4 p-4 bg-[#111827] border border-[#374151] rounded-2xl shadow-xl">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={onBack}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-mono uppercase tracking-wider bg-[#1F2937] border border-[#374151] text-[#D1D5DB] hover:bg-[#374151] hover:text-[#F9FAFB] rounded-lg transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to Reader</span>
          </button>

          <div>
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 text-[10px] font-mono uppercase tracking-wider bg-[#1F2937] text-[#3B82F6] border border-[#374151] rounded">
                {sessionData.domain}
              </span>
              <h2 className="font-serif text-base font-bold text-[#F9FAFB] tracking-tight truncate max-w-sm md:max-w-md">
                {sessionData.source_title}
              </h2>
            </div>
            <div className="flex items-center gap-1.5 mt-0.5 text-[11px] text-[#9CA3AF]">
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
            className="flex items-center gap-2 px-4 py-2 text-xs font-semibold bg-[#10B981] hover:bg-[#059669] text-white rounded-xl shadow-md transition-all active:scale-[0.98]"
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
            className={`flex items-center gap-2 px-4 py-2 text-xs font-semibold rounded-xl shadow-md transition-all active:scale-[0.98] ${
              userTurnCount === 0
                ? "bg-[#1F2937] text-[#9CA3AF] border border-[#374151] cursor-not-allowed opacity-60"
                : isReady
                  ? "bg-[#10B981] hover:bg-[#059669] text-white"
                  : "bg-[#3B82F6] hover:bg-[#2563EB] text-white"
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
      </header>

      {/* Error Banner */}
      {turnError && (
        <div
          className="flex items-center gap-2 p-3.5 bg-[#F43F5E]/15 border border-[#F43F5E] rounded-xl text-[#F43F5E] text-xs font-mono"
          role="alert"
        >
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{turnError}</span>
        </div>
      )}

      {/* Two-Column Split Layout on Desktop */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column (Desktop Sidebar lg:col-span-4 — Concept Brief & Telemetry) */}
        <aside className="lg:col-span-4 space-y-5">
          {/* Student Brain Meter */}
          <StudentBrainMeter stage={stage} />

          {/* Session Telemetry & Pedagogical Rules Card */}
          <div className="bg-[#111827] border border-[#374151] rounded-2xl p-5 space-y-4 shadow-lg">
            <div className="flex items-center justify-between border-b border-[#1F2937] pb-3">
              <span className="font-mono text-xs uppercase tracking-widest text-[#9CA3AF]">
                Session Telemetry
              </span>
              <span className="font-mono text-xs text-[#3B82F6]">
                {userTurnCount} {userTurnCount === 1 ? "Turn" : "Turns"}
              </span>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs font-mono">
              <div className="p-3 bg-[#0B0F17] rounded-xl border border-[#1F2937] space-y-1">
                <span className="text-[#9CA3AF] text-[10px] uppercase flex items-center gap-1">
                  <Type className="w-3 h-3 text-[#3B82F6]" />
                  Text Turns
                </span>
                <span className="text-base font-bold text-[#F9FAFB]">{textTurnCount}</span>
              </div>
              <div className="p-3 bg-[#0B0F17] rounded-xl border border-[#1F2937] space-y-1">
                <span className="text-[#9CA3AF] text-[10px] uppercase flex items-center gap-1">
                  <Mic className="w-3 h-3 text-[#3B82F6]" />
                  Voice Turns
                </span>
                <span className="text-base font-bold text-[#F9FAFB]">{voiceTurnCount}</span>
              </div>
            </div>

            {/* Flagged Jargon Counter */}
            <div className="p-3 bg-[#0B0F17] rounded-xl border border-[#1F2937] space-y-2">
              <div className="flex items-center justify-between text-xs font-mono">
                <span className="text-[#9CA3AF] text-[10px] uppercase flex items-center gap-1">
                  <AlertCircle className="w-3 h-3 text-[#F43F5E]" />
                  Flagged Jargon
                </span>
                <span
                  className={`text-xs font-bold ${
                    allFlaggedJargon.length > 0 ? "text-[#F43F5E]" : "text-[#10B981]"
                  }`}
                >
                  {allFlaggedJargon.length}
                </span>
              </div>

              {allFlaggedJargon.length > 0 ? (
                <div className="flex flex-wrap gap-1 pt-1">
                  {allFlaggedJargon.map((jargon) => (
                    <span
                      key={jargon}
                      className="px-2 py-0.5 text-[10px] font-mono bg-[#F43F5E]/15 border border-[#F43F5E]/40 text-[#F43F5E] rounded"
                    >
                      {jargon}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-[11px] text-[#9CA3AF] leading-tight">
                  No unexplained technical terms flagged yet.
                </p>
              )}
            </div>

            {/* Feynman Pedagogical Rules Reminder */}
            <div className="p-3.5 bg-[#0B0F17] border border-[#1F2937] rounded-xl space-y-2">
              <span className="font-mono text-[10px] uppercase tracking-widest text-[#3B82F6] flex items-center gap-1">
                <GraduationCap className="w-3.5 h-3.5" />
                Feynman Principle
              </span>
              <p className="text-xs text-[#9CA3AF] leading-relaxed">
                Explain causal mechanisms in plain language. The Student AI has never read the
                source text. Avoid dropping technical buzzwords without defining what they mean.
              </p>
            </div>
          </div>
        </aside>

        {/* Right Column (Main Dialogue Studio lg:col-span-8) */}
        <section className="lg:col-span-8 space-y-4">
          <div className="p-5 bg-[#0B0F17] border border-[#374151] rounded-2xl shadow-inner min-h-[440px] flex flex-col justify-between space-y-4">
            <ChatDialogue turns={turns} isGenerating={isGenerating} />
            {sessionData.status === "completed" ? (
              <div className="p-4 bg-[#111827] border border-[#374151] rounded-xl flex flex-col sm:flex-row items-center justify-between gap-3 text-center sm:text-left">
                <span className="text-xs text-[#9CA3AF]">
                  This session is completed. Review the dialogue above or inspect your evaluation
                  scorecard.
                </span>
                {effectiveEvaluation && (
                  <button
                    type="button"
                    onClick={() => setShowScorecard(true)}
                    className="flex items-center gap-1.5 px-3 py-1.5 bg-[#10B981] hover:bg-[#059669] text-white rounded-lg text-xs font-semibold shrink-0 transition-colors"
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
          </div>
        </section>
      </div>
    </div>
  );
}
