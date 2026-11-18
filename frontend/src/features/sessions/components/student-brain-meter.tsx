import { CheckCircle2, Cpu, HelpCircle, Lightbulb } from "lucide-react";
import type { ComprehensionStageType } from "../api/sessions-api";

interface StudentBrainMeterProps {
  stage: ComprehensionStageType;
  coveredPillarsCount?: number;
  totalPillars?: number;
  onEvaluateClick?: () => void;
}

interface StageConfig {
  label: string;
  shortLabel: string;
  nonSpoilerLabel: string;
  description: string;
  percentage: number;
  badgeClass: string;
  icon: typeof HelpCircle;
}

const STAGE_CONFIG: Record<ComprehensionStageType, StageConfig> = {
  confused: {
    label: "Confused Novice",
    shortLabel: "Stage 1",
    nonSpoilerLabel: "Listening",
    description: "Unfamiliar with the core concepts. Needs plain, jargon-free analogies.",
    percentage: 25,
    badgeClass: "bg-[#F43F5E]/15 text-[#F43F5E] border-[#F43F5E]/40",
    icon: HelpCircle,
  },
  grasping_basics: {
    label: "Grasping Basics",
    shortLabel: "Stage 2",
    nonSpoilerLabel: "Grasping Basics",
    description: "Understands the broad metaphor. Looking for how the pieces connect.",
    percentage: 50,
    badgeClass: "bg-[#F59E0B]/15 text-[#F59E0B] border-[#F59E0B]/40",
    icon: Lightbulb,
  },
  probing_mechanisms: {
    label: "Probing Mechanisms",
    shortLabel: "Stage 3",
    nonSpoilerLabel: "Probing Mechanisms",
    description: "Probing causal chains, edge cases, and failure modes under the hood.",
    percentage: 75,
    badgeClass: "bg-[#18181B] text-[#FAFAFA] border-[#3F3F46]",
    icon: Cpu,
  },
  ready_for_evaluation: {
    label: "Ready for Evaluation",
    shortLabel: "Stage 4",
    nonSpoilerLabel: "Ready to Evaluate",
    description: "Concepts are clear and coherent without jargon crutches. Ready for scoring.",
    percentage: 100,
    badgeClass: "bg-[#10B981]/15 text-[#10B981] border-[#10B981]/40",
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
  onEvaluateClick,
}: StudentBrainMeterProps) {
  const current = STAGE_CONFIG[stage] ?? STAGE_CONFIG.confused;
  const isPillarMode = totalPillars > 0;
  const isReady =
    stage === "ready_for_evaluation" || (isPillarMode && coveredPillarsCount >= totalPillars);
  const IconComponent = isReady ? CheckCircle2 : current.icon;
  const currentIdx = ORDERED_STAGES.indexOf(stage);

  const statusBadgeClass = isReady
    ? "bg-[#10B981]/15 text-[#10B981] border-[#10B981]/40"
    : current.badgeClass;
  const statusLabel = isPillarMode
    ? isReady
      ? "Ready to Evaluate"
      : current.nonSpoilerLabel
    : current.label;
  const statusDescription =
    isPillarMode && isReady
      ? "Core mechanisms covered in plain language. Ready for scoring."
      : current.description;

  return (
    <div
      className="px-4 py-3 bg-[#121215] border border-[#27272A] rounded-2xl flex flex-col gap-2.5 shadow-sm font-sans"
      role="region"
      aria-label="Student Brain Meter"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <div
            className={`w-7 h-7 rounded-lg flex items-center justify-center border shrink-0 ${statusBadgeClass}`}
            aria-hidden="true"
          >
            <IconComponent className="w-3.5 h-3.5" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              {isPillarMode ? (
                <span className="text-xs text-[#A1A1AA]">
                  <span className="font-mono font-semibold text-[#FAFAFA]">
                    {coveredPillarsCount} / {totalPillars}
                  </span>{" "}
                  Core Mechanisms Covered
                </span>
              ) : (
                <span className="text-[11px] font-mono uppercase tracking-wider text-[#71717A]">
                  Student Brain
                </span>
              )}
              <span
                className={`px-2 py-0.5 text-[11px] font-semibold rounded-md border ${statusBadgeClass}`}
              >
                {statusLabel}
              </span>
            </div>
            <p className="text-xs text-[#A1A1AA] mt-0.5 truncate max-w-sm sm:max-w-md">
              {statusDescription}
            </p>
          </div>
        </div>

        {isReady && onEvaluateClick && (
          <button
            type="button"
            onClick={onEvaluateClick}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl shadow transition-all active:scale-[0.98] shrink-0"
          >
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>Evaluate Session</span>
          </button>
        )}
      </div>

      {/* Segmented Progress Bar: dynamic pillars if totalPillars > 0, fallback 4-stage otherwise */}
      {isPillarMode ? (
        <div
          className="grid gap-2 pt-0.5"
          style={{ gridTemplateColumns: `repeat(${totalPillars}, minmax(0, 1fr))` }}
        >
          {Array.from({ length: totalPillars }, (_, idx) => {
            const isCovered = idx < coveredPillarsCount;
            return (
              <div key={idx} className="space-y-1">
                <div
                  className={`h-1.5 rounded-full transition-all duration-300 ${
                    isCovered ? "bg-[#10B981]" : "bg-[#27272A]"
                  }`}
                />
                <span
                  className={`block text-[10px] font-mono text-center truncate ${
                    isCovered ? "text-[#FAFAFA] font-semibold" : "text-[#71717A]"
                  }`}
                >
                  {idx + 1}
                </span>
              </div>
            );
          })}
        </div>
      ) : (
        <div className="grid grid-cols-4 gap-2 pt-0.5">
          {ORDERED_STAGES.map((s, idx) => {
            const isCompleted = idx < currentIdx;
            const isCurrent = idx === currentIdx;

            let barColor = "bg-[#27272A]";
            if (isCompleted || isCurrent) {
              barColor = "bg-[#10B981]";
            }

            return (
              <div key={s} className="space-y-1">
                <div className={`h-1.5 rounded-full transition-all duration-300 ${barColor}`} />
                <span
                  className={`block text-[10px] font-mono text-center truncate ${
                    isCurrent ? "text-[#FAFAFA] font-semibold" : "text-[#71717A]"
                  }`}
                >
                  {STAGE_CONFIG[s].shortLabel}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
