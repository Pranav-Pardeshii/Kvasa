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
    badgeClass: "bg-[#F43F5E]/15 text-[#F43F5E] border-[#E11D48]/50",
    icon: HelpCircle,
  },
  grasping_basics: {
    label: "Grasping Basics",
    shortLabel: "Stage 2",
    description: "Understands the broad metaphor. Looking for how the pieces connect.",
    percentage: 50,
    badgeClass: "bg-[#F59E0B]/15 text-[#F59E0B] border-[#D97706]/50",
    icon: Lightbulb,
  },
  probing_mechanisms: {
    label: "Probing Mechanisms",
    shortLabel: "Stage 3",
    description: "Probing causal chains, edge cases, and failure modes under the hood.",
    percentage: 75,
    badgeClass: "bg-[#3B82F6]/15 text-[#3B82F6] border-[#2563EB]/50",
    icon: Cpu,
  },
  ready_for_evaluation: {
    label: "Ready for Evaluation",
    shortLabel: "Stage 4",
    description: "Concepts are clear and coherent without jargon crutches. Ready for scoring.",
    percentage: 100,
    badgeClass: "bg-[#10B981]/15 text-[#10B981] border-[#059669]/50",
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

  return (
    <div
      className="p-4 bg-[#111827] border border-[#374151] rounded-xl shadow-md space-y-3"
      role="region"
      aria-label="Student Brain Meter"
    >
      <div className="flex items-center gap-2.5">
        <div
          className={`w-8 h-8 rounded-lg flex items-center justify-center border ${current.badgeClass}`}
          aria-hidden="true"
        >
          <IconComponent className="w-4 h-4" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono uppercase tracking-wider text-[#9CA3AF]">
              Student Brain
            </span>
            <span
              className={`px-2 py-0.5 text-[11px] font-medium rounded-full border ${current.badgeClass}`}
            >
              {current.label}
            </span>
          </div>
          <p className="text-xs text-[#9CA3AF] mt-0.5">{current.description}</p>
        </div>
      </div>

      {/* 4-Step Progress Bar */}
      <div className="space-y-1.5">
        <div className="grid grid-cols-4 gap-1.5">
          {ORDERED_STAGES.map((s, idx) => {
            const currentIdx = ORDERED_STAGES.indexOf(stage);
            const isCompleted = idx < currentIdx;
            const isCurrent = idx === currentIdx;

            let barColor = "bg-[#1F2937]";
            if (isCompleted) {
              barColor = "bg-[#3B82F6]";
            } else if (isCurrent) {
              barColor = isReady ? "bg-[#10B981] animate-pulse" : "bg-[#3B82F6]";
            }

            return (
              <div key={s} className="space-y-1">
                <div className={`h-1.5 rounded-full transition-all duration-300 ${barColor}`} />
                <span
                  className={`block text-[10px] font-mono text-center truncate ${
                    isCurrent ? "text-[#F9FAFB] font-medium" : "text-[#6B7280]"
                  }`}
                >
                  {STAGE_CONFIG[s].shortLabel}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {isReady && onEvaluateClick && (
        <button
          type="button"
          onClick={onEvaluateClick}
          className="w-full flex items-center justify-center gap-1.5 px-3.5 py-2 text-xs font-semibold bg-[#10B981] hover:bg-[#059669] text-white rounded-lg shadow-md transition-colors"
        >
          <CheckCircle2 className="w-3.5 h-3.5" />
          <span>Evaluate Session</span>
        </button>
      )}
    </div>
  );
}
