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
      className="flex-1 space-y-6 overflow-y-auto pr-1 font-sans"
      role="log"
      aria-label="Teaching dialogue session"
    >
      {turns.map((turn) => {
        const isStudent = turn.role === "student";
        const hasFlaggedJargon = Boolean(turn.flagged_jargon && turn.flagged_jargon.length > 0);

        return (
          <div
            key={turn.id}
            className={`flex flex-col gap-2 ${isStudent ? "items-start" : "items-end"}`}
          >
            {/* Turn Header */}
            <div className="flex items-center gap-2 text-xs text-[#71717A] px-1 font-mono">
              {isStudent ? (
                <>
                  <div className="w-5 h-5 rounded-full bg-[#10B981]/15 border border-[#10B981]/30 flex items-center justify-center text-[#10B981]">
                    <GraduationCap className="w-3 h-3" />
                  </div>
                  <span className="font-semibold text-[#FAFAFA] font-sans">Student</span>
                </>
              ) : (
                <>
                  <span className="font-semibold text-[#FAFAFA] font-sans">Teacher (You)</span>
                  {turn.input_mode === "voice" && (
                    <span className="inline-flex items-center gap-1 px-1.5 py-0.5 text-[10px] font-mono bg-[#18181B] border border-[#27272A] text-[#A1A1AA] rounded">
                      <Mic className="w-2.5 h-2.5 text-[#10B981]" />
                      <span>Voice</span>
                    </span>
                  )}
                  <div className="w-5 h-5 rounded-full bg-[#18181B] border border-[#27272A] flex items-center justify-center text-[#A1A1AA]">
                    <User className="w-3 h-3" />
                  </div>
                </>
              )}
              <span className="text-[10px] text-[#71717A]">Turn {turn.turn_order}</span>
            </div>

            {/* Bubble */}
            <div
              className={`max-w-[88%] md:max-w-[78%] rounded-2xl p-4 shadow-sm text-sm leading-relaxed ${
                isStudent
                  ? "bg-[#121215] border border-[#27272A] text-[#FAFAFA] rounded-tl-sm"
                  : "bg-[#18181B] border border-[#27272A] text-[#FAFAFA] rounded-tr-sm"
              }`}
            >
              {/* Flagged Jargon Callout Chips (Coral #F43F5E) */}
              {isStudent && hasFlaggedJargon && (
                <div className="mb-3 space-y-1.5" role="alert">
                  <div className="flex flex-wrap gap-1.5">
                    {turn.flagged_jargon.map((word) => (
                      <span
                        key={word}
                        className="inline-flex items-center gap-1.5 px-2.5 py-1 bg-[#F43F5E]/15 border border-[#F43F5E]/40 text-[#F43F5E] font-mono text-xs rounded-md font-medium"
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
        <div className="flex items-start gap-2.5">
          <div className="w-5 h-5 rounded-full bg-[#10B981]/15 border border-[#10B981]/30 flex items-center justify-center text-[#10B981]">
            <GraduationCap className="w-3 h-3" />
          </div>
          <div className="p-3.5 bg-[#121215] border border-[#27272A] rounded-2xl rounded-tl-sm flex items-center gap-2.5 text-xs text-[#A1A1AA] font-mono">
            <Loader2 className="w-3.5 h-3.5 animate-spin text-[#10B981]" />
            <span>Student AI is formulating a Socratic response...</span>
          </div>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
