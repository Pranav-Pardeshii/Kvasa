import { useEffect, useRef } from "react";
import { motion } from "motion/react";
import { AlertCircle, GraduationCap, Loader2, Mic, User } from "lucide-react";

import type { SessionTurn } from "../api/sessions-api";

interface ChatDialogueProps {
  turns: SessionTurn[];
  isGenerating?: boolean;
}

export function ChatDialogue({ turns, isGenerating = false }: ChatDialogueProps) {
  const bottomRef = useRef<HTMLDivElement>(null);
  const hasMountedRef = useRef(false);
  const prevTurnCountRef = useRef(turns.length);
  const prevGeneratingRef = useRef(isGenerating);

  useEffect(() => {
    if (!hasMountedRef.current) {
      hasMountedRef.current = true;
      prevTurnCountRef.current = turns.length;
      prevGeneratingRef.current = isGenerating;
      return;
    }

    const turnsIncreased = turns.length > prevTurnCountRef.current;
    const startedGenerating = !prevGeneratingRef.current && isGenerating;

    prevTurnCountRef.current = turns.length;
    prevGeneratingRef.current = isGenerating;

    if (turnsIncreased || startedGenerating) {
      if (typeof bottomRef.current?.scrollIntoView === "function") {
        bottomRef.current.scrollIntoView({ behavior: "smooth" });
      }
    }
  }, [turns.length, isGenerating]);

  return (
    <div
      className="flex-1 space-y-6 pr-1 font-sans"
      role="log"
      aria-label="Teaching dialogue session"
    >
      {turns.map((turn) => {
        const isStudent = turn.role === "student";
        const hasFlaggedJargon = Boolean(turn.flagged_jargon && turn.flagged_jargon.length > 0);

        return (
          <motion.div
            key={turn.id}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18, ease: "easeOut" }}
            className={`flex flex-col gap-1.5 ${isStudent ? "items-start" : "items-end"}`}
          >
            {/* Turn Header */}
            <div className="flex items-center gap-2 text-xs text-[var(--ink-muted)] px-1">
              {isStudent ? (
                <>
                  <div className="w-6 h-6 rounded-full bg-[var(--oil-viridian-wash)] border border-[var(--oil-viridian-border)] flex items-center justify-center text-[var(--oil-viridian)]">
                    <GraduationCap className="w-3.5 h-3.5" />
                  </div>
                  <span className="font-serif text-sm font-semibold text-[var(--ink-primary)] leading-none">
                    Student
                  </span>
                </>
              ) : (
                <>
                  {turn.input_mode === "voice" && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 text-[10px] font-mono bg-[var(--surface-well)] border border-[var(--border-faint)] text-[var(--ink-secondary)] rounded-md">
                      <Mic className="w-2.5 h-2.5 text-[var(--oil-primary)]" />
                      <span>Voice</span>
                    </span>
                  )}
                  <span className="font-serif text-sm font-semibold text-[var(--ink-primary)] leading-none">
                    Teacher (You)
                  </span>
                  <div className="w-6 h-6 rounded-full bg-[var(--oil-primary-wash)] border border-[var(--oil-primary-border)] flex items-center justify-center text-[var(--oil-primary)]">
                    <User className="w-3.5 h-3.5" />
                  </div>
                </>
              )}
            </div>

            {/* Bubble */}
            <div
              className={`min-w-[4.5rem] max-w-[88%] md:max-w-[78%] px-4 py-3 font-serif text-[16px] leading-relaxed text-[var(--ink-primary)] ${
                isStudent ? "sketch-box" : "sketch-box-alt"
              }`}
              style={!isStudent ? { background: "var(--surface-well)" } : undefined}
            >
              {/* Flagged Jargon Callout Chips (Burnt Sienna dashed) */}
              {isStudent && hasFlaggedJargon && (
                <div className="mb-3 space-y-1.5 font-sans" role="alert">
                  <div className="flex flex-wrap gap-1.5">
                    {turn.flagged_jargon.map((word) => (
                      <span
                        key={word}
                        className="pigment-tag bg-[var(--oil-sienna-wash)] text-[var(--oil-sienna)] border-dashed border-[var(--oil-sienna)] text-sm"
                      >
                        <AlertCircle className="w-3 h-3 shrink-0" />
                        <span>Flagged Jargon: &ldquo;{word}&rdquo;</span>
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <p className="whitespace-pre-wrap">{turn.content}</p>
            </div>
          </motion.div>
        );
      })}

      {/* Generating / Thinking Indicator */}
      {isGenerating && (
        <div className="flex items-start gap-2.5">
          <div className="w-6 h-6 rounded-full bg-[var(--oil-primary-wash)] border border-[var(--oil-primary-border)] flex items-center justify-center text-[var(--oil-primary)] shrink-0 mt-1">
            <GraduationCap className="w-3.5 h-3.5" />
          </div>
          <div className="px-4 py-3 rounded-[14px_6px_16px_8px] border-[1.5px] border-dashed border-[var(--border-hairline)] bg-[var(--surface-card)] flex items-center gap-2.5">
            <Loader2 className="w-4 h-4 animate-spin text-[var(--oil-primary)] shrink-0" />
            <span className="font-serif italic text-sm text-[var(--ink-secondary)] leading-none">
              Student AI is formulating a Socratic response...
            </span>
          </div>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
