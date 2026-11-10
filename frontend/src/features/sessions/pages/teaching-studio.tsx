import { useState } from "react";
import { AlertCircle, ArrowLeft, ShieldCheck, Sparkles } from "lucide-react";

import { useAuth } from "../../auth/auth-provider";
import {
  submitTurn,
  submitVoiceTurn,
  type ComprehensionStageType,
  type SessionTurn,
  type TeachingSessionDetail,
} from "../api/sessions-api";
import { ChatDialogue } from "../components/chat-dialogue";
import { StudentBrainMeter } from "../components/student-brain-meter";
import { StudioInput } from "../components/studio-input";

interface TeachingStudioProps {
  initialSession: TeachingSessionDetail;
  onBack: () => void;
  onEvaluate?: (session: TeachingSessionDetail) => void;
}

export function TeachingStudio({ initialSession, onBack, onEvaluate }: TeachingStudioProps) {
  const { session: authSession } = useAuth();
  const token = authSession?.access_token ?? "";

  const [sessionData, setSessionData] = useState<TeachingSessionDetail>(initialSession);
  const [turns, setTurns] = useState<SessionTurn[]>(initialSession.turns ?? []);
  const [stage, setStage] = useState<ComprehensionStageType>(
    initialSession.comprehension_stage ?? "confused",
  );
  const [isGenerating, setIsGenerating] = useState(false);
  const [turnError, setTurnError] = useState<string | null>(null);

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

  return (
    <div className="max-w-4xl mx-auto space-y-5 py-4">
      {/* Studio Header Toolbar */}
      <header className="flex flex-wrap items-center justify-between gap-4 p-4 bg-[#111827] border border-slate-800 rounded-2xl shadow-md">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={onBack}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-slate-900 border border-slate-800 text-slate-300 hover:bg-slate-800 hover:text-white rounded-lg transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to Reader</span>
          </button>

          <div>
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 text-[10px] font-mono uppercase tracking-wider bg-slate-800 text-blue-400 border border-slate-700 rounded">
                {sessionData.domain}
              </span>
              <h2 className="text-sm font-semibold text-white tracking-tight truncate max-w-sm md:max-w-md">
                {sessionData.source_title}
              </h2>
            </div>
            <div className="flex items-center gap-1.5 mt-0.5 text-[11px] text-slate-400">
              <ShieldCheck className="w-3 h-3 text-emerald-400" />
              <span>Epistemically Isolated Student AI (Zero Prior Knowledge)</span>
            </div>
          </div>
        </div>

        {stage === "ready_for_evaluation" && (
          <button
            type="button"
            onClick={() => onEvaluate?.(sessionData)}
            className="flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg shadow-md transition-colors"
          >
            <Sparkles className="w-3.5 h-3.5 text-amber-300" />
            <span>Ready for Judge Evaluation</span>
          </button>
        )}
      </header>

      {/* Student Brain Meter */}
      <StudentBrainMeter stage={stage} onEvaluateClick={() => onEvaluate?.(sessionData)} />

      {/* Error banner */}
      {turnError && (
        <div
          className="flex items-center gap-2 p-3 bg-rose-950/80 border border-rose-800/80 rounded-xl text-rose-200 text-xs"
          role="alert"
        >
          <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
          <span>{turnError}</span>
        </div>
      )}

      {/* Socratic Dialogue View */}
      <div className="p-4 bg-[#0E131F] border border-slate-800 rounded-2xl shadow-inner min-h-[400px] flex flex-col justify-between space-y-4">
        <ChatDialogue turns={turns} isGenerating={isGenerating} />
        <StudioInput
          busy={isGenerating}
          onSendText={handleSendText}
          onSendVoice={handleSendVoice}
        />
      </div>
    </div>
  );
}
