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
    <div className="max-w-4xl mx-auto space-y-6 py-2">
      {/* 1. Mastery Status Banner */}
      <section
        className={`p-6 rounded-2xl border flex flex-col md:flex-row items-center justify-between gap-6 shadow-xl ${
          isMastered ? "bg-[#10B981]/15 border-[#059669]" : "bg-[#F59E0B]/15 border-[#D97706]"
        }`}
        aria-label="Mastery Status"
      >
        <div className="flex items-center gap-4">
          <div
            className={`p-3 rounded-xl border ${
              isMastered
                ? "bg-[#10B981]/20 border-[#10B981]/40 text-[#10B981]"
                : "bg-[#F59E0B]/20 border-[#F59E0B]/40 text-[#F59E0B]"
            }`}
          >
            {isMastered ? (
              <CheckCircle2 className="w-8 h-8" />
            ) : (
              <AlertCircle className="w-8 h-8" />
            )}
          </div>
          <div>
            <span
              className={`font-mono text-xs uppercase tracking-widest ${
                isMastered ? "text-[#10B981]" : "text-[#F59E0B]"
              }`}
            >
              Cognitive Verdict
            </span>
            <h2 className="text-xl sm:text-2xl font-serif font-bold text-[#F9FAFB] tracking-tight">
              {isMastered ? "Mastery Achieved! Added to Knowledge Graph" : "Needs Refinement"}
            </h2>
            <p className="text-xs text-[#9CA3AF] mt-0.5">
              {isMastered
                ? "Your plain-language causal explanation satisfied the epistemic ground-truth rubric."
                : "Review the missed mechanisms below and attempt another teaching session."}
            </p>
          </div>
        </div>

        {/* Score & Progression Badges */}
        <div className="flex items-center gap-4 shrink-0">
          <div className="text-right">
            <span className="text-[10px] font-mono uppercase tracking-wider text-[#9CA3AF] block">
              Overall Score
            </span>
            <span className="font-mono text-3xl sm:text-4xl font-bold text-[#F9FAFB]">
              {evaluation.overall_score}
              <span className="text-sm text-[#9CA3AF]">/100</span>
            </span>
          </div>

          <div className="h-10 w-px bg-[#374151]" />

          <div className="space-y-1.5">
            <div className="flex items-center gap-1.5 px-3 py-1 bg-[#F59E0B]/20 border border-[#D97706] rounded-full">
              <Zap className="w-3.5 h-3.5 text-[#F59E0B] fill-current" />
              <span className="font-mono text-xs font-bold text-[#F59E0B]">
                +{evaluation.xp_awarded} XP
              </span>
            </div>
            <div className="flex items-center gap-1.5 text-xs text-[#9CA3AF] font-mono">
              <TrendingUp className="w-3.5 h-3.5 text-[#3B82F6]" />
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
              className="bg-[#111827] border border-[#374151] rounded-2xl p-5 text-center space-y-3 shadow-lg"
            >
              <span className="font-mono text-xs uppercase tracking-wider text-[#9CA3AF] block">
                {metric.label}
              </span>
              <div className="relative w-20 h-20 mx-auto">
                <svg viewBox="0 0 36 36" className="w-full h-full -rotate-90">
                  <circle cx="18" cy="18" r="15.9" fill="none" stroke="#1F2937" strokeWidth="2.8" />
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
                  <span className="font-mono text-lg font-bold text-[#F9FAFB]">
                    {metric.score}%
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </section>

      {/* 3. Judge Synthesis */}
      <section className="bg-[#111827] border border-[#374151] rounded-2xl p-6 shadow-lg space-y-3">
        <div className="flex items-center gap-2">
          <Scale className="w-4 h-4 text-[#3B82F6]" />
          <h3 className="font-mono text-xs uppercase tracking-widest text-[#9CA3AF]">
            Judge Synthesis & Cognitive Feedback
          </h3>
        </div>
        <p className="text-sm sm:text-base text-[#D1D5DB] leading-relaxed font-sans">
          {evaluation.feedback_summary}
        </p>
      </section>

      {/* 4. Qualitative Breakdown (Covered vs Missed Points) */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {/* Covered Points */}
        <div className="bg-[#111827] border border-[#374151] rounded-2xl p-6 space-y-4 shadow-lg">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-[#10B981]" />
            <h3 className="font-mono text-xs uppercase tracking-widest text-[#10B981]">
              Covered Mechanisms ({evaluation.covered_points.length})
            </h3>
          </div>
          <ul className="space-y-2.5">
            {evaluation.covered_points.map((point, idx) => (
              <li key={idx} className="flex items-start gap-2.5 text-xs sm:text-sm text-[#D1D5DB]">
                <CheckCircle2 className="w-4 h-4 text-[#10B981] shrink-0 mt-0.5" />
                <span>{point}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Missed Points */}
        <div className="bg-[#111827] border border-[#374151] rounded-2xl p-6 space-y-4 shadow-lg">
          <div className="flex items-center gap-2">
            <XCircle className="w-4 h-4 text-[#F43F5E]" />
            <h3 className="font-mono text-xs uppercase tracking-widest text-[#F43F5E]">
              Missed Opportunities & Gaps ({evaluation.missed_points.length})
            </h3>
          </div>
          <ul className="space-y-2.5">
            {evaluation.missed_points.map((point, idx) => (
              <li key={idx} className="flex items-start gap-2.5 text-xs sm:text-sm text-[#D1D5DB]">
                <XCircle className="w-4 h-4 text-[#F43F5E] shrink-0 mt-0.5" />
                <span>{point}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {/* 5. Footer Actions */}
      <footer className="pt-4 flex flex-wrap items-center justify-center gap-4">
        {onViewInGraph && (
          <button
            type="button"
            onClick={onViewInGraph}
            className="flex items-center gap-2 px-6 py-2.5 bg-[#10B981] hover:bg-[#059669] text-white rounded-xl text-sm font-semibold shadow-lg shadow-emerald-950/40 transition-all active:scale-[0.98]"
          >
            <Network className="w-4 h-4" />
            <span>View in Knowledge Graph</span>
          </button>
        )}
        {onViewTranscript && (
          <button
            type="button"
            onClick={onViewTranscript}
            className="flex items-center gap-2 px-5 py-2.5 bg-[#1F2937] hover:bg-[#374151] border border-[#374151] text-[#F9FAFB] rounded-xl text-sm font-medium transition-colors"
          >
            <span>View Socratic Dialogue</span>
          </button>
        )}
        <button
          type="button"
          onClick={onRetry}
          className="flex items-center gap-2 px-5 py-2.5 bg-[#1F2937] hover:bg-[#374151] border border-[#374151] text-[#F9FAFB] rounded-xl text-sm font-medium transition-colors"
        >
          <RotateCcw className="w-4 h-4" />
          <span>Retry Teaching</span>
        </button>
        <button
          type="button"
          onClick={onBackToFeed}
          className="flex items-center gap-2 px-6 py-2.5 bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-xl text-sm font-semibold shadow-lg transition-colors active:scale-[0.98]"
        >
          <span>Back to Feed / Reader</span>
        </button>
      </footer>
    </div>
  );
}
