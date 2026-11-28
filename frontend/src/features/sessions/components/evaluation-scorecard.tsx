import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  GitMerge,
  MessageSquare,
  Network,
  RotateCcw,
  Scale,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from "lucide-react";

import type { SessionEvaluationResponse } from "../api/sessions-api";

interface EvaluationScorecardProps {
  evaluation: SessionEvaluationResponse;
  onRetry: () => void;
  onBackToFeed: () => void;
  onViewInGraph?: () => void;
  onViewTranscript?: () => void;
  onReReadSource?: (sourceId: string) => void;
}

export function EvaluationScorecard({
  evaluation,
  onRetry,
  onBackToFeed,
  onViewInGraph,
  onViewTranscript,
  onReReadSource,
}: EvaluationScorecardProps) {
  const nodeStatus = evaluation.node_status;
  const isGroundedOrSynthesized = nodeStatus === "grounded" || nodeStatus === "synthesized";
  const totalPillars = evaluation.total_pillars ?? 0;
  const pillarVerdicts = evaluation.pillar_verdicts ?? [];
  const solidCount = pillarVerdicts.filter(
    (v) => v.status === "solid" || v.status === "previously_verified",
  ).length;

  const hasMisconception = Boolean(
    evaluation.misconception_caught && evaluation.misconception_caught.trim(),
  );
  const unresolvedJargon = evaluation.unresolved_jargon ?? [];
  const plainLanguagePassed = unresolvedJargon.length === 0;
  const stressTestPassed = evaluation.stress_test_passed;

  const bannerConfig = (() => {
    switch (nodeStatus) {
      case "synthesized":
        return {
          title: "Concept Synthesized",
          subtitle: "All mechanisms grounded and bridged into your Knowledge Graph.",
          borderClass: "border-[#10B981]/50",
          iconBoxClass: "bg-[#10B981]/15 border-[#10B981]/30 text-[#10B981]",
          Icon: GitMerge,
        };
      case "grounded":
        return {
          title: "Model Grounded",
          subtitle: "Your plain-language causal model passed all epistemic gates.",
          borderClass: "border-[#10B981]/50",
          iconBoxClass: "bg-[#10B981]/15 border-[#10B981]/30 text-[#10B981]",
          Icon: CheckCircle2,
        };
      case "misaligned":
        return {
          title: "Misconception Caught",
          subtitle: "An unaddressed causal trap held back grounding. Inspect the note below.",
          borderClass: "border-[#F43F5E]/50",
          iconBoxClass: "bg-[#F43F5E]/15 border-[#F43F5E]/30 text-[#F43F5E]",
          Icon: ShieldAlert,
        };
      case "forming":
      default:
        return {
          title:
            totalPillars > 0
              ? `Model Forming — ${solidCount} of ${totalPillars} Solid`
              : "Model Forming",
          subtitle:
            "Review the causal gaps below, then re-read the source or reinforce remaining pillars.",
          borderClass: "border-[#F59E0B]/50",
          iconBoxClass: "bg-[#F59E0B]/15 border-[#F59E0B]/30 text-[#F59E0B]",
          Icon: AlertCircle,
        };
    }
  })();

  const BannerIcon = bannerConfig.Icon;

  return (
    <div className="max-w-4xl mx-auto space-y-6 py-2 font-sans">
      {/* 1. Honest Epistemic Status Banner */}
      <section
        className={`p-6 sm:p-8 rounded-2xl border bg-[#121215] text-[#FAFAFA] flex flex-col md:flex-row items-start md:items-center justify-between gap-6 shadow-xl ${bannerConfig.borderClass}`}
        aria-label="Epistemic Verification Status"
      >
        <div className="flex items-center gap-4">
          <div className={`p-3 rounded-2xl border shrink-0 ${bannerConfig.iconBoxClass}`}>
            <BannerIcon className="w-7 h-7" />
          </div>
          <div>
            <h2 className="text-xl sm:text-2xl font-bold text-[#FAFAFA] tracking-tight">
              {bannerConfig.title}
            </h2>
            <p className="text-xs sm:text-sm text-[#A1A1AA] mt-1 leading-relaxed">
              {bannerConfig.subtitle}
            </p>
          </div>
        </div>

        {totalPillars > 0 && (
          <div className="text-left md:text-right shrink-0">
            <span className="text-xs text-[#71717A] block">Mechanisms Verified</span>
            <span className="font-mono text-2xl sm:text-3xl font-bold text-[#FAFAFA]">
              {solidCount}
              <span className="text-sm text-[#71717A]"> / {totalPillars}</span>
            </span>
          </div>
        )}
      </section>

      {/* 2. Three Binary Epistemic Gate Pills */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-4" aria-label="Epistemic Gates">
        {/* Gate 1: Misconception Check */}
        <div
          className={`bg-[#121215] border rounded-2xl p-4 space-y-1.5 ${
            !hasMisconception ? "border-[#27272A]" : "border-[#F43F5E]/40"
          }`}
        >
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-medium text-[#A1A1AA]">Misconception Check</span>
            {!hasMisconception ? (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-semibold rounded-md bg-[#10B981]/15 text-[#10B981] border border-[#10B981]/30">
                <ShieldCheck className="w-3 h-3" />
                Clear
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-semibold rounded-md bg-[#F43F5E]/15 text-[#F43F5E] border border-[#F43F5E]/30">
                <XCircle className="w-3 h-3" />
                Flagged
              </span>
            )}
          </div>
          <p className="text-xs text-[#FAFAFA] leading-relaxed">
            {hasMisconception
              ? evaluation.misconception_caught
              : "No false causal beliefs left uncorrected."}
          </p>
        </div>

        {/* Gate 2: Plain Language Check */}
        <div
          className={`bg-[#121215] border rounded-2xl p-4 space-y-1.5 ${
            plainLanguagePassed ? "border-[#27272A]" : "border-[#F59E0B]/40"
          }`}
        >
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-medium text-[#A1A1AA]">Plain Language Check</span>
            {plainLanguagePassed ? (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-semibold rounded-md bg-[#10B981]/15 text-[#10B981] border border-[#10B981]/30">
                <CheckCircle2 className="w-3 h-3" />
                Passed
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-semibold rounded-md bg-[#F59E0B]/15 text-[#F59E0B] border border-[#F59E0B]/30">
                <AlertCircle className="w-3 h-3" />
                Jargon Crutch
              </span>
            )}
          </div>
          <p className="text-xs text-[#FAFAFA] leading-relaxed">
            {plainLanguagePassed
              ? "Explained mechanisms in everyday terms."
              : `Unexplained terms: ${unresolvedJargon.join(", ")}`}
          </p>
        </div>

        {/* Gate 3: Stress-Test Check */}
        <div
          className={`bg-[#121215] border rounded-2xl p-4 space-y-1.5 ${
            stressTestPassed ? "border-[#27272A]" : "border-[#F59E0B]/40"
          }`}
        >
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-medium text-[#A1A1AA]">Stress-Test Check</span>
            {stressTestPassed ? (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-semibold rounded-md bg-[#10B981]/15 text-[#10B981] border border-[#10B981]/30">
                <CheckCircle2 className="w-3 h-3" />
                Defended
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-semibold rounded-md bg-[#F59E0B]/15 text-[#F59E0B] border border-[#F59E0B]/30">
                <AlertCircle className="w-3 h-3" />
                Unverified
              </span>
            )}
          </div>
          <p className="text-xs text-[#FAFAFA] leading-relaxed">
            {stressTestPassed
              ? "Coherently defended edge-case or cross-concept probe."
              : "Counterfactual boundary case was not yet defended."}
          </p>
        </div>
      </section>

      {/* 3. Judge Mentor Synthesis */}
      <section className="bg-[#121215] border border-[#27272A] rounded-2xl p-6 shadow-lg space-y-2.5">
        <div className="flex items-center gap-2">
          <Scale className="w-4 h-4 text-[#10B981]" />
          <h3 className="text-xs font-semibold text-[#A1A1AA]">Judge Mentor Synthesis</h3>
        </div>
        <p className="text-sm sm:text-base text-[#FAFAFA] leading-relaxed">
          {evaluation.debrief_summary}
        </p>
      </section>

      {/* 4. Mechanism Breakdown */}
      {pillarVerdicts.length > 0 && (
        <section
          className="bg-[#121215] border border-[#27272A] rounded-2xl p-6 shadow-lg space-y-4"
          aria-label="Mechanism Breakdown"
        >
          <div className="flex items-center justify-between gap-3 border-b border-[#27272A] pb-3">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-[#10B981]" />
              <h3 className="text-xs font-semibold text-[#A1A1AA]">Mechanism Breakdown</h3>
            </div>
            <span className="text-xs text-[#71717A] font-mono">
              {solidCount} / {totalPillars}
            </span>
          </div>

          <div className="divide-y divide-[#27272A]">
            {pillarVerdicts.map((v) => {
              const badgeStyle =
                v.status === "solid" || v.status === "previously_verified"
                  ? "bg-[#10B981]/15 text-[#10B981] border-[#10B981]/30"
                  : v.status === "shaky"
                    ? "bg-[#F59E0B]/15 text-[#F59E0B] border-[#F59E0B]/30"
                    : "bg-[#F43F5E]/15 text-[#F43F5E] border-[#F43F5E]/30";

              const statusLabel =
                v.status === "solid"
                  ? "Solid"
                  : v.status === "previously_verified"
                    ? "Previously Verified"
                    : v.status === "shaky"
                      ? "Shaky"
                      : "Untouched";

              return (
                <div key={v.pillar_index} className="py-3.5 first:pt-1 last:pb-1 space-y-2">
                  <div className="flex items-center justify-between gap-2 flex-wrap">
                    <div className="flex items-center gap-2.5 min-w-0">
                      <span className="text-xs font-mono text-[#71717A] shrink-0">
                        {v.pillar_index + 1}.
                      </span>
                      <h4 className="text-sm font-medium text-[#FAFAFA]">{v.pillar_name}</h4>
                    </div>
                    <span
                      className={`px-2 py-0.5 text-[11px] font-semibold rounded-md border shrink-0 ${badgeStyle}`}
                    >
                      {statusLabel}
                    </span>
                  </div>

                  {v.evidence_quote && (
                    <blockquote className="pl-3 border-l-2 border-[#10B981]/50 text-xs text-[#A1A1AA] italic">
                      &ldquo;{v.evidence_quote}&rdquo;
                    </blockquote>
                  )}

                  {v.gap_note && (
                    <p className="text-xs text-[#A1A1AA] leading-relaxed">{v.gap_note}</p>
                  )}
                </div>
              );
            })}
          </div>
        </section>
      )}

      {/* 5. Footer Actions */}
      <footer className="pt-4 flex flex-wrap items-center justify-center gap-3">
        {onViewInGraph && (
          <button
            type="button"
            onClick={onViewInGraph}
            className="flex items-center gap-2 px-5 py-2.5 bg-[#10B981] hover:bg-[#059669] text-[#09090B] rounded-xl text-sm font-semibold shadow-lg transition-all active:scale-[0.98]"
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
            <MessageSquare className="w-4 h-4" />
            <span>View Socratic Dialogue</span>
          </button>
        )}
        {!isGroundedOrSynthesized && onReReadSource && (
          <button
            type="button"
            onClick={() => onReReadSource(evaluation.source_id)}
            className="flex items-center gap-2 px-5 py-2.5 bg-[#18181B] hover:bg-[#27272A] border border-[#27272A] text-[#FAFAFA] rounded-xl text-sm font-medium transition-colors active:scale-[0.98]"
          >
            <BookOpen className="w-4 h-4" />
            <span>Re-read Source & Continue</span>
          </button>
        )}
        <button
          type="button"
          onClick={onRetry}
          className="flex items-center gap-2 px-5 py-2.5 bg-[#18181B] hover:bg-[#27272A] border border-[#27272A] text-[#FAFAFA] rounded-xl text-sm font-medium transition-colors active:scale-[0.98]"
        >
          <RotateCcw className="w-4 h-4" />
          <span>
            {!isGroundedOrSynthesized && totalPillars > 0
              ? "Reinforce Remaining Gaps"
              : "Reinforce Concept"}
          </span>
        </button>
        <button
          type="button"
          onClick={onBackToFeed}
          className="flex items-center gap-2 px-5 py-2.5 bg-[#18181B] hover:bg-[#27272A] border border-[#27272A] text-[#FAFAFA] rounded-xl text-sm font-semibold transition-colors active:scale-[0.98]"
        >
          <span>Back to Feed</span>
        </button>
      </footer>
    </div>
  );
}
