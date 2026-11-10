import { useEffect, useRef } from "react";
import { AlertCircle, Bot, Loader2, Mic, User } from "lucide-react";
import type { SessionTurn } from "../api/sessions-api";

interface ChatDialogueProps {
  turns: SessionTurn[];
  isGenerating?: boolean;
}

export function ChatDialogue({ turns, isGenerating = false }: ChatDialogueProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (typeof bottomRef.current?.scrollIntoView === "function") {
      bottomRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [turns, isGenerating]);

  return (
    <div
      className="space-y-5 overflow-y-auto max-h-[62vh] pr-2 scrollbar-thin scrollbar-thumb-slate-800"
      role="log"
      aria-label="Teaching dialogue session"
    >
      {turns.map((turn) => {
        const isStudent = turn.role === "student";
        const hasFlaggedJargon = Boolean(turn.flagged_jargon && turn.flagged_jargon.length > 0);

        return (
          <div
            key={turn.id}
            className={`flex flex-col gap-1.5 ${isStudent ? "items-start" : "items-end"}`}
          >
            {/* Turn Header */}
            <div className="flex items-center gap-2 text-xs text-slate-400 px-1">
              {isStudent ? (
                <>
                  <div className="w-5 h-5 rounded-full bg-blue-900/60 border border-blue-700/60 flex items-center justify-center text-blue-300">
                    <Bot className="w-3 h-3" />
                  </div>
                  <span className="font-medium text-slate-300">Curious Student</span>
                </>
              ) : (
                <>
                  <span className="font-medium text-slate-300">You (Teacher)</span>
                  {turn.input_mode === "voice" && (
                    <span className="inline-flex items-center gap-1 px-1.5 py-0.5 text-[10px] font-mono bg-purple-950/70 border border-purple-800/80 text-purple-300 rounded">
                      <Mic className="w-2.5 h-2.5" />
                      <span>Voice</span>
                    </span>
                  )}
                  <div className="w-5 h-5 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center text-slate-300">
                    <User className="w-3 h-3" />
                  </div>
                </>
              )}
              <span className="text-[10px] text-slate-500 font-mono">Turn {turn.turn_order}</span>
            </div>

            {/* Bubble */}
            <div
              className={`max-w-[85%] md:max-w-[75%] rounded-2xl p-4 shadow-sm text-sm leading-relaxed ${
                isStudent
                  ? "bg-[#111827] border border-slate-800 text-slate-200"
                  : "bg-blue-600 text-white rounded-br-none"
              }`}
            >
              {/* Flagged Jargon Callout Banner (Coral #F43F5E) */}
              {isStudent && hasFlaggedJargon && (
                <div
                  className="mb-3 p-2.5 bg-rose-950/80 border border-rose-800/80 rounded-lg text-rose-200 space-y-1.5 text-xs"
                  role="alert"
                >
                  <div className="flex items-center gap-1.5 font-semibold text-rose-300">
                    <AlertCircle className="w-3.5 h-3.5 text-rose-400" />
                    <span>Unexplained Jargon Detected</span>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {turn.flagged_jargon.map((word) => (
                      <span
                        key={word}
                        className="px-2 py-0.5 bg-rose-900/60 border border-rose-700/60 text-rose-100 rounded text-[11px] font-mono"
                      >
                        {word}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <p className="whitespace-pre-wrap">{turn.content}</p>
            </div>
          </div>
        );
      })}

      {/* Generating / Thinking Indicator */}
      {isGenerating && (
        <div className="flex items-start gap-2">
          <div className="w-5 h-5 rounded-full bg-blue-900/60 border border-blue-700/60 flex items-center justify-center text-blue-300">
            <Bot className="w-3 h-3" />
          </div>
          <div className="p-3 bg-[#111827] border border-slate-800 rounded-2xl rounded-tl-none flex items-center gap-2 text-xs text-slate-400">
            <Loader2 className="w-3.5 h-3.5 animate-spin text-blue-400" />
            <span>Student is analyzing your explanation...</span>
          </div>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
