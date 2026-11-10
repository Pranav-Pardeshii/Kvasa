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
    badgeClass: "bg-rose-950/60 text-rose-300 border-rose-800/80",
    icon: HelpCircle,
  },
  grasping_basics: {
    label: "Grasping Basics",
    shortLabel: "Stage 2",
    description: "Understands the broad metaphor. Looking for how the pieces connect.",
    percentage: 50,
    badgeClass: "bg-amber-950/60 text-amber-300 border-amber-800/80",
    icon: Lightbulb,
  },
  probing_mechanisms: {
    label: "Probing Mechanisms",
    shortLabel: "Stage 3",
    description: "Probing causal chains, edge cases, and failure modes under the hood.",
    percentage: 75,
    badgeClass: "bg-blue-950/60 text-blue-300 border-blue-800/80",
    icon: Cpu,
  },
  ready_for_evaluation: {
    label: "Ready for Evaluation",
    shortLabel: "Stage 4",
    description: "Concepts are clear and coherent without jargon crutches. Ready for scoring.",
    percentage: 100,
    badgeClass: "bg-emerald-950/60 text-emerald-300 border-emerald-800/80",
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
      className="p-4 bg-[#111827] border border-slate-800 rounded-xl shadow-md space-y-3"
      role="region"
      aria-label="Student Brain Meter"
    >
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div
            className={`w-8 h-8 rounded-lg flex items-center justify-center border ${current.badgeClass}`}
            aria-hidden="true"
          >
            <IconComponent className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-mono uppercase tracking-wider text-slate-400">
                Student Brain
              </span>
              <span
                className={`px-2 py-0.5 text-[11px] font-medium rounded-full border ${current.badgeClass}`}
              >
                {current.label}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-0.5">{current.description}</p>
          </div>
        </div>

        {isReady && onEvaluateClick && (
          <button
            type="button"
            onClick={onEvaluateClick}
            className="flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg shadow-md transition-colors"
          >
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>Evaluate Session</span>
          </button>
        )}
      </div>

      {/* 4-Step Progress Bar */}
      <div className="space-y-1.5">
        <div className="grid grid-cols-4 gap-1.5">
          {ORDERED_STAGES.map((s, idx) => {
            const currentIdx = ORDERED_STAGES.indexOf(stage);
            const isCompleted = idx < currentIdx;
            const isCurrent = idx === currentIdx;

            let barColor = "bg-slate-800";
            if (isCompleted) {
              barColor = "bg-blue-600";
            } else if (isCurrent) {
              barColor = isReady ? "bg-emerald-500 animate-pulse" : "bg-blue-500";
            }

            return (
              <div key={s} className="space-y-1">
                <div className={`h-1.5 rounded-full transition-all duration-300 ${barColor}`} />
                <span
                  className={`block text-[10px] font-mono text-center truncate ${
                    isCurrent ? "text-slate-200 font-medium" : "text-slate-500"
                  }`}
                >
                  {STAGE_CONFIG[s].shortLabel}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

