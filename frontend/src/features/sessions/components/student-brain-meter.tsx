import { CheckCircle2, Cpu, HelpCircle, Lightbulb } from "lucide-react";
import type { ComprehensionStageType } from "../api/sessions-api";

interface StudentBrainMeterProps {
  stage: ComprehensionStageType;
  onEvaluateClick?: () => void;
}

interface StageConfig {
  label: string;
  shortLabel: string;
  description: string;
  percentage: number;
  badgeClass: string;
  icon: typeof HelpCircle;
}

const STAGE_CONFIG: Record<ComprehensionStageType, StageConfig> = {
  confused: {
    label: "Confused Novice",
    shortLabel: "Stage 1",
    description: "Unfamiliar with the core concepts. Needs plain, jargon-free analogies.",
    percentage: 25,
    badgeClass: "bg-[#F43F5E]/15 text-[#F43F5E] border-[#F43F5E]/40",
    icon: HelpCircle,
  },
  grasping_basics: {
    label: "Grasping Basics",
    shortLabel: "Stage 2",
    description: "Understands the broad metaphor. Looking for how the pieces connect.",
    percentage: 50,
    badgeClass: "bg-[#F59E0B]/15 text-[#F59E0B] border-[#F59E0B]/40",
    icon: Lightbulb,
  },
  probing_mechanisms: {
    label: "Probing Mechanisms",
    shortLabel: "Stage 3",
    description: "Probing causal chains, edge cases, and failure modes under the hood.",
    percentage: 75,
    badgeClass: "bg-[#3B82F6]/15 text-[#3B82F6] border-[#3B82F6]/40",
    icon: Cpu,
  },
  ready_for_evaluation: {
    label: "Ready for Evaluation",
    shortLabel: "Stage 4",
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

export function StudentBrainMeter({ stage, onEvaluateClick }: StudentBrainMeterProps) {
  const current = STAGE_CONFIG[stage] ?? STAGE_CONFIG.confused;
  const IconComponent = current.icon;
  const isReady = stage === "ready_for_evaluation";
  const currentIdx = ORDERED_STAGES.indexOf(stage);

  return (
    <div
      className="px-4 py-3 bg-[#121215] border border-[#27272A] rounded-2xl flex flex-col gap-2.5 shadow-sm font-sans"
      role="region"
      aria-label="Student Brain Meter"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5 min-w-0">
          <div
            className={`w-7 h-7 rounded-lg flex items-center justify-center border shrink-0 ${current.badgeClass}`}
            aria-hidden="true"
          >
            <IconComponent className="w-3.5 h-3.5" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-[11px] font-mono uppercase tracking-wider text-[#71717A]">
                Student Brain
              </span>
              <span
                className={`px-2 py-0.5 text-[11px] font-semibold rounded-md border ${current.badgeClass}`}
              >
                {current.label}
              </span>
            </div>
            <p className="text-xs text-[#A1A1AA] mt-0.5 truncate max-w-sm sm:max-w-md">
              {current.description}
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

      {/* 4-Step Progress Bar */}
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
    </div>
  );
}
