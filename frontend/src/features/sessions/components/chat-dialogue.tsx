import { useEffect, useRef } from "react";
import { AlertCircle, GraduationCap, Loader2, Mic, User } from "lucide-react";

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
      className="space-y-5 overflow-y-auto max-h-[60vh] pr-2 scrollbar-thin scrollbar-thumb-[#1F2937]"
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
            <div className="flex items-center gap-2 text-xs text-[#9CA3AF] px-1 font-mono">
              {isStudent ? (
                <>
                  <div className="w-5 h-5 rounded-full bg-[#111827] border border-[#374151] flex items-center justify-center text-[#3B82F6]">
                    <GraduationCap className="w-3 h-3" />
                  </div>
                  <span className="font-semibold text-[#D1D5DB]">Student</span>
                </>
              ) : (
                <>
                  <span className="font-semibold text-[#D1D5DB]">Teacher (You)</span>
                  {turn.input_mode === "voice" && (
                    <span className="inline-flex items-center gap-1 px-1.5 py-0.5 text-[10px] font-mono bg-[#3B82F6]/20 border border-[#3B82F6]/40 text-[#3B82F6] rounded">
                      <Mic className="w-2.5 h-2.5" />
                      <span>Voice</span>
                    </span>
                  )}
                  <div className="w-5 h-5 rounded-full bg-[#1F2937] border border-[#374151] flex items-center justify-center text-[#9CA3AF]">
                    <User className="w-3 h-3" />
                  </div>
                </>
              )}
              <span className="text-[10px] text-[#6B7280]">Turn {turn.turn_order}</span>
            </div>

            {/* Bubble */}
            <div
              className={`max-w-[85%] md:max-w-[75%] rounded-2xl p-4 shadow-sm text-sm leading-relaxed ${
                isStudent
                  ? "bg-[#111827] border border-[#1F2937] text-[#D1D5DB] rounded-tl-sm"
                  : "bg-[#3B82F6]/10 border border-[#3B82F6]/40 text-[#F9FAFB] rounded-tr-sm"
              }`}
            >
              {/* Flagged Jargon Callout Chips (Coral #F43F5E) */}
              {isStudent && hasFlaggedJargon && (
                <div className="mb-3 space-y-1.5" role="alert">
                  <div className="flex flex-wrap gap-1.5">
                    {turn.flagged_jargon.map((word) => (
                      <span
                        key={word}
                        className="inline-flex items-center gap-1.5 px-2.5 py-1 bg-[#F43F5E]/15 border border-[#F43F5E] text-[#F43F5E] font-mono text-xs rounded-md"
                      >
                        <AlertCircle className="w-3 h-3 shrink-0" />
                        <span>Flagged Jargon: "{word}"</span>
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
          <div className="w-5 h-5 rounded-full bg-[#111827] border border-[#374151] flex items-center justify-center text-[#3B82F6]">
            <GraduationCap className="w-3 h-3" />
          </div>
          <div className="p-3 bg-[#111827] border border-[#1F2937] rounded-2xl rounded-tl-sm flex items-center gap-2 text-xs text-[#9CA3AF] font-mono">
            <Loader2 className="w-3.5 h-3.5 animate-spin text-[#3B82F6]" />
            <span>Student AI is formulating a Socratic response...</span>
          </div>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
