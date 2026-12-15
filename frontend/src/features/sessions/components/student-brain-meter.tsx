import { CheckCircle2, Cpu, HelpCircle, Lightbulb } from "lucide-react";
import type { ComprehensionStageType } from "../api/sessions-api";

interface StudentBrainMeterProps {
  stage: ComprehensionStageType;
  coveredPillarsCount?: number;
  totalPillars?: number;
  readyToVerify?: boolean;
  onEvaluateClick?: () => void;
  compact?: boolean;
}

interface StageConfig {
  label: string;
  shortLabel: string;
  nonSpoilerLabel: string;
  description: string;
  badgeClass: string;
  icon: typeof HelpCircle;
}

const STAGE_CONFIG: Record<ComprehensionStageType, StageConfig> = {
  confused: {
    label: "Confused Novice",
    shortLabel: "Stage 1",
    nonSpoilerLabel: "Listening",
    description: "Unfamiliar with the core concepts. Needs plain, jargon-free analogies.",
    badgeClass:
      "bg-[var(--surface-well)] text-[var(--ink-secondary)] border-[var(--border-hairline)]",
    icon: HelpCircle,
  },
  grasping_basics: {
    label: "Grasping Basics",
    shortLabel: "Stage 2",
    nonSpoilerLabel: "Grasping Basics",
    description: "Understands the broad metaphor. Looking for how the pieces connect.",
    badgeClass:
      "bg-[var(--oil-ochre-wash)] text-[var(--oil-ochre)] border-[var(--oil-ochre-border)]",
    icon: Lightbulb,
  },
  probing_mechanisms: {
    label: "Probing Mechanisms",
    shortLabel: "Stage 3",
    nonSpoilerLabel: "Probing Mechanisms",
    description: "Probing causal chains, edge cases, and failure modes under the hood.",
    badgeClass:
      "bg-[var(--oil-ochre-wash)] text-[var(--oil-ochre)] border-[var(--oil-ochre-border)]",
    icon: Cpu,
  },
  ready_for_evaluation: {
    label: "Ready to Verify",
    shortLabel: "Stage 4",
    nonSpoilerLabel: "Ready to Verify",
    description: "Core mechanisms and boundary stress-tests verified. Ready for debrief.",
    badgeClass:
      "bg-[var(--oil-viridian-wash)] text-[var(--oil-viridian)] border-[var(--oil-viridian-border)]",
    icon: CheckCircle2,
  },
};

const ORDERED_STAGES: ComprehensionStageType[] = [
  "confused",
  "grasping_basics",
  "probing_mechanisms",
  "ready_for_evaluation",
];

export function StudentBrainMeter({
  stage,
  coveredPillarsCount = 0,
  totalPillars = 0,
  readyToVerify = false,
  onEvaluateClick,
  compact = false,
}: StudentBrainMeterProps) {
  const current = STAGE_CONFIG[stage] ?? STAGE_CONFIG.confused;
  const isPillarMode = totalPillars > 0;
  // Driven strictly by authoritative backend readyToVerify flag
  const isReady = readyToVerify;
  const IconComponent = isReady ? CheckCircle2 : current.icon;
  const currentIdx = ORDERED_STAGES.indexOf(stage);

  const statusBadgeClass = isReady
    ? "bg-[var(--oil-viridian-wash)] text-[var(--oil-viridian)] border-[var(--oil-viridian-border)]"
    : current.badgeClass;
  const statusLabel = isPillarMode
    ? isReady
      ? "Ready to Verify"
      : current.nonSpoilerLabel
    : current.label;
  const statusDescription = isReady
    ? "Core mechanisms and stress-tests clear. Ready to lock session and reveal debrief."
    : current.description;

  return (
    <div
      className={
        compact
          ? "py-2 flex flex-col gap-2 font-sans"
          : "sketch-box px-4 py-3 flex flex-col gap-2.5 font-sans"
      }
      role="region"
      aria-label="Student Brain Meter"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <div
            className={`${compact ? "w-6 h-6" : "w-7 h-7"} rounded-lg flex items-center justify-center border shrink-0 ${statusBadgeClass}`}
            aria-hidden="true"
          >
            <IconComponent className="w-3.5 h-3.5" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              {isPillarMode ? (
                <span className="text-xs text-[var(--ink-secondary)]">
                  <span className="font-mono font-semibold text-[var(--ink-primary)]">
                    {coveredPillarsCount} / {totalPillars}
                  </span>{" "}
                  Core Mechanisms Solid
                </span>
              ) : (
                <span className="text-xs font-medium text-[var(--ink-secondary)]">
                  Student Comprehension
                </span>
              )}
              <span
                className={`calm-stage-stamp px-2.5 py-0.5 font-serif text-xs font-semibold leading-none rounded-[10px_4px_11px_5px/5px_10px_4px_10px] border ${statusBadgeClass}`}
              >
                {statusLabel}
              </span>
            </div>
            {!compact && (
              <p className="font-serif text-xs text-[var(--ink-secondary)] mt-0.5 truncate max-w-sm sm:max-w-md">
                {statusDescription}
              </p>
            )}
          </div>
        </div>

        {!compact && isReady && onEvaluateClick && (
          <button
            type="button"
            onClick={onEvaluateClick}
            className="btn-brush text-sm py-1.5 px-3.5 shrink-0"
          >
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>Finish &amp; Verify</span>
          </button>
        )}
      </div>

      {/* Calm Brushed Progress Dashes */}
      {isPillarMode ? (
        <div
          className="grid gap-2 pt-0.5"
          style={{ gridTemplateColumns: `repeat(${totalPillars}, minmax(0, 1fr))` }}
        >
          {Array.from({ length: totalPillars }, (_, idx) => {
            const isCovered = idx < coveredPillarsCount;
            return (
              <div
                key={idx}
                className={`h-[7px] rounded-[40%_60%_45%_55%/70%_40%_60%_30%] transition-all duration-300 ${
                  isCovered
                    ? "bg-[var(--oil-viridian)]"
                    : "bg-[var(--surface-well)] border border-[var(--border-faint)]"
                }`}
              />
            );
          })}
        </div>
      ) : (
        <div className="grid grid-cols-4 gap-2 pt-0.5">
          {ORDERED_STAGES.map((s, idx) => {
            const isCompleted = idx < currentIdx;
            const isCurrent = idx === currentIdx;
            const barColor =
              isCompleted || isCurrent
                ? "bg-[var(--oil-viridian)]"
                : "bg-[var(--surface-well)] border border-[var(--border-faint)]";

            return (
              <div
                key={s}
                className={`h-[7px] rounded-[40%_60%_45%_55%/70%_40%_60%_30%] transition-all duration-300 ${barColor}`}
              />
            );
          })}
        </div>
      )}
    </div>
  );
}
