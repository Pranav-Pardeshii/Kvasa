import {
  AlertCircle,
  CheckCircle2,
  Network,
  RotateCcw,
  Scale,
  TrendingUp,
  XCircle,
  Zap,
} from "lucide-react";

import type { SessionEvaluationResponse } from "../api/sessions-api";

interface EvaluationScorecardProps {
  evaluation: SessionEvaluationResponse;
  onRetry: () => void;
  onBackToFeed: () => void;
  onViewInGraph?: () => void;
  onViewTranscript?: () => void;
}

export function EvaluationScorecard({
  evaluation,
  onRetry,
  onBackToFeed,
  onViewInGraph,
  onViewTranscript,
}: EvaluationScorecardProps) {
  const isMastered = evaluation.overall_score >= 70;

  const getScoreColor = (score: number): string => {
    if (score >= 70) return "#10B981";
    if (score >= 50) return "#F59E0B";
    return "#F43F5E";
  };

  const scoreMetrics = [
    { label: "Accuracy", score: evaluation.accuracy_score },
    { label: "Clarity", score: evaluation.clarity_score },
    { label: "Simplicity", score: evaluation.jargon_simplicity_score },
    { label: "Completeness", score: evaluation.completeness_score },
  ];

  return (
    <div className="max-w-4xl mx-auto space-y-6 py-2 font-sans">
      {/* 1. Mastery Status Banner */}
      <section
        className={`p-6 sm:p-8 rounded-2xl border flex flex-col md:flex-row items-center justify-between gap-6 shadow-xl ${
          isMastered
            ? "bg-[#121215] border-[#10B981]/50 text-[#FAFAFA]"
            : "bg-[#121215] border-[#F59E0B]/50 text-[#FAFAFA]"
        }`}
        aria-label="Mastery Status"
      >
        <div className="flex items-center gap-4">
          <div
            className={`p-3 rounded-2xl border shrink-0 ${
              isMastered
                ? "bg-[#10B981]/15 border-[#10B981]/30 text-[#10B981]"
                : "bg-[#F59E0B]/15 border-[#F59E0B]/30 text-[#F59E0B]"
            }`}
          >
            {isMastered ? (
              <CheckCircle2 className="w-8 h-8" />
            ) : (
              <AlertCircle className="w-8 h-8" />
            )}
          </div>
          <div>
            <h2 className="text-xl sm:text-2xl font-bold text-[#FAFAFA] tracking-tight">
              {isMastered ? "Mastery Achieved! Added to Knowledge Graph" : "Needs Refinement"}
            </h2>
            <p className="text-xs text-[#A1A1AA] mt-1 leading-relaxed">
              {isMastered
                ? "Your plain-language causal explanation satisfied the epistemic ground-truth rubric."
                : "Review the missed mechanisms below and attempt another teaching session."}
            </p>
          </div>
        </div>

        {/* Score & Progression Badges */}
        <div className="flex items-center gap-5 shrink-0">
          <div className="text-right">
            <span className="text-[10px] font-mono uppercase tracking-wider text-[#71717A] block">
              Overall Score
            </span>
            <span className="font-mono text-3xl sm:text-4xl font-bold text-[#FAFAFA]">
              {evaluation.overall_score}
              <span className="text-sm text-[#71717A]">/100</span>
            </span>
          </div>

          <div className="h-10 w-px bg-[#27272A]" />

          <div className="space-y-1.5">
            <div className="flex items-center gap-1.5 px-3 py-1 bg-[#F59E0B]/15 border border-[#F59E0B]/30 rounded-full">
              <Zap className="w-3.5 h-3.5 text-[#F59E0B] fill-current" />
              <span className="font-mono text-xs font-bold text-[#F59E0B]">
                +{evaluation.xp_awarded} XP
              </span>
            </div>
            <div className="flex items-center gap-1.5 text-xs text-[#A1A1AA] font-mono">
              <TrendingUp className="w-3.5 h-3.5 text-[#10B981]" />
              <span>Level {evaluation.user_profile.student_level}</span>
            </div>
          </div>
        </div>
      </section>

      {/* 2. Sub-Score Matrix (4 Circular Gauges) */}
      <section className="grid grid-cols-2 md:grid-cols-4 gap-4" aria-label="Score Matrix">
        {scoreMetrics.map((metric) => {
          const color = getScoreColor(metric.score);
          const circumference = 2 * Math.PI * 15.9;
          const strokeDashoffset = circumference - (metric.score / 100) * circumference;

          return (
            <div
              key={metric.label}
              className="bg-[#121215] border border-[#27272A] rounded-2xl p-5 text-center space-y-3 shadow-lg"
            >
              <span className="font-mono text-xs uppercase tracking-wider text-[#A1A1AA] block font-medium">
                {metric.label}
              </span>
              <div className="relative w-20 h-20 mx-auto">
                <svg viewBox="0 0 36 36" className="w-full h-full -rotate-90">
                  <circle cx="18" cy="18" r="15.9" fill="none" stroke="#27272A" strokeWidth="2.8" />
                  <circle
                    cx="18"
                    cy="18"
                    r="15.9"
                    fill="none"
                    stroke={color}
                    strokeWidth="2.8"
                    strokeLinecap="round"
                    strokeDasharray={circumference}
                    strokeDashoffset={strokeDashoffset}
                    className="transition-all duration-700 ease-out"
                  />
                </svg>
                <div className="absolute inset-0 flex items-center justify-center">
                  <span className="font-mono text-lg font-bold text-[#FAFAFA]">
                    {metric.score}%
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </section>

      {/* 3. Judge Synthesis */}
      <section className="bg-[#121215] border border-[#27272A] rounded-2xl p-6 shadow-lg space-y-2.5">
        <div className="flex items-center gap-2">
          <Scale className="w-4 h-4 text-[#10B981]" />
          <h3 className="font-mono text-xs uppercase tracking-wider text-[#A1A1AA] font-semibold">
            Judge Synthesis & Cognitive Feedback
          </h3>
        </div>
        <p className="text-sm sm:text-base text-[#FAFAFA] leading-relaxed">
          {evaluation.feedback_summary}
        </p>
      </section>

      {/* 4. Qualitative Breakdown (Covered vs Missed Points) */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {/* Covered Points */}
        <div className="bg-[#121215] border border-[#27272A] rounded-2xl p-6 space-y-4 shadow-lg">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-[#10B981]" />
            <h3 className="font-mono text-xs uppercase tracking-wider text-[#10B981] font-semibold">
              Covered Mechanisms ({evaluation.covered_points.length})
            </h3>
          </div>
          <ul className="space-y-2.5">
            {evaluation.covered_points.map((point, idx) => (
              <li key={idx} className="flex items-start gap-2.5 text-xs sm:text-sm text-[#FAFAFA]">
                <CheckCircle2 className="w-4 h-4 text-[#10B981] shrink-0 mt-0.5" />
                <span>{point}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Missed Points */}
        <div className="bg-[#121215] border border-[#27272A] rounded-2xl p-6 space-y-4 shadow-lg">
          <div className="flex items-center gap-2">
            <XCircle className="w-4 h-4 text-[#F43F5E]" />
            <h3 className="font-mono text-xs uppercase tracking-wider text-[#F43F5E] font-semibold">
              Missed Opportunities & Gaps ({evaluation.missed_points.length})
            </h3>
          </div>
          <ul className="space-y-2.5">
            {evaluation.missed_points.map((point, idx) => (
              <li key={idx} className="flex items-start gap-2.5 text-xs sm:text-sm text-[#FAFAFA]">
                <XCircle className="w-4 h-4 text-[#F43F5E] shrink-0 mt-0.5" />
                <span>{point}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {/* 5. Footer Actions */}
      <footer className="pt-4 flex flex-wrap items-center justify-center gap-3">
        {onViewInGraph && (
          <button
            type="button"
            onClick={onViewInGraph}
            className="flex items-center gap-2 px-6 py-2.5 bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl text-sm font-semibold shadow-lg transition-all active:scale-[0.98]"
          >
            <Network className="w-4 h-4" />
            <span>View in Knowledge Graph</span>
          </button>
        )}
        {onViewTranscript && (
          <button
            type="button"
            onClick={onViewTranscript}
            className="flex items-center gap-2 px-5 py-2.5 bg-[#18181B] hover:bg-[#27272A] border border-[#27272A] text-[#FAFAFA] rounded-xl text-sm font-medium transition-colors active:scale-[0.98]"
          >
            <span>View Socratic Dialogue</span>
          </button>
        )}
        <button
          type="button"
          onClick={onRetry}
          className="flex items-center gap-2 px-5 py-2.5 bg-[#18181B] hover:bg-[#27272A] border border-[#27272A] text-[#FAFAFA] rounded-xl text-sm font-medium transition-colors active:scale-[0.98]"
        >
          <RotateCcw className="w-4 h-4" />
          <span>Retry Teaching</span>
        </button>
        <button
          type="button"
          onClick={onBackToFeed}
          className="flex items-center gap-2 px-6 py-2.5 bg-[#18181B] hover:bg-[#27272A] border border-[#27272A] text-[#FAFAFA] rounded-xl text-sm font-semibold transition-colors active:scale-[0.98]"
        >
          <span>Back to Feed / Reader</span>
        </button>
      </footer>
    </div>
  );
}
