import { motion } from "motion/react";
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
          borderClass: "border-[var(--oil-viridian-border)]",
          iconBoxClass:
            "bg-[var(--oil-viridian-wash)] border-[var(--oil-viridian-border)] text-[var(--oil-viridian)]",
          Icon: GitMerge,
        };
      case "grounded":
        return {
          title: "Model Grounded",
          subtitle: "Your plain-language causal model passed all epistemic gates.",
          borderClass: "border-[var(--oil-viridian-border)]",
          iconBoxClass:
            "bg-[var(--oil-viridian-wash)] border-[var(--oil-viridian-border)] text-[var(--oil-viridian)]",
          Icon: CheckCircle2,
        };
      case "misaligned":
        return {
          title: "Misconception Caught",
          subtitle: "An unaddressed causal trap held back grounding. Inspect the note below.",
          borderClass: "border-[var(--oil-sienna-border)]",
          iconBoxClass:
            "bg-[var(--oil-sienna-wash)] border-[var(--oil-sienna-border)] text-[var(--oil-sienna)]",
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
          borderClass: "border-[var(--oil-ochre-border)]",
          iconBoxClass:
            "bg-[var(--oil-ochre-wash)] border-[var(--oil-ochre-border)] text-[var(--oil-ochre)]",
          Icon: AlertCircle,
        };
    }
  })();

  const BannerIcon = bannerConfig.Icon;

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2, ease: "easeOut" }}
      className="max-w-4xl mx-auto space-y-6 py-2 font-sans"
    >
      {/* 1. Honest Epistemic Status Banner */}
      <section
        className={`sketch-box p-6 sm:p-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-6 ${bannerConfig.borderClass}`}
        aria-label="Epistemic Verification Status"
      >
        <div className="flex items-center gap-4">
          <div className={`p-3 rounded-2xl border shrink-0 ${bannerConfig.iconBoxClass}`}>
            <BannerIcon className="w-7 h-7" />
          </div>
          <div>
            <h2 className="font-display text-2xl sm:text-3xl font-bold text-[var(--ink-primary)] tracking-tight">
              {bannerConfig.title}
            </h2>
            <p className="font-serif text-sm text-[var(--ink-secondary)] mt-1 leading-relaxed">
              {bannerConfig.subtitle}
            </p>
          </div>
        </div>

        {totalPillars > 0 && (
          <div className="text-left md:text-right shrink-0">
            <span className="text-xs text-[var(--ink-muted)] block">Mechanisms Verified</span>
            <span className="font-mono text-2xl sm:text-3xl font-bold text-[var(--ink-primary)]">
              {solidCount}
              <span className="text-sm text-[var(--ink-muted)]"> / {totalPillars}</span>
            </span>
          </div>
        )}
      </section>

      {/* 2. Three Binary Epistemic Gate Cards */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-4" aria-label="Epistemic Gates">
        {/* Gate 1: Misconception Check */}
        <div
          className={`sketch-box p-4 space-y-2 ${
            hasMisconception ? "border-[var(--oil-sienna-border)]" : ""
          }`}
        >
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-medium text-[var(--ink-secondary)]">
              Misconception Check
            </span>
            {!hasMisconception ? (
              <span className="pigment-tag text-sm bg-[var(--oil-viridian-wash)] text-[var(--oil-viridian)]">
                <ShieldCheck className="w-3 h-3" />
                <span>Clear</span>
              </span>
            ) : (
              <span className="pigment-tag text-sm bg-[var(--oil-sienna-wash)] text-[var(--oil-sienna)]">
                <XCircle className="w-3 h-3" />
                <span>Flagged</span>
              </span>
            )}
          </div>
          <p className="font-serif text-xs sm:text-sm text-[var(--ink-primary)] leading-relaxed">
            {hasMisconception
              ? evaluation.misconception_caught
              : "No false causal beliefs left uncorrected."}
          </p>
        </div>

        {/* Gate 2: Plain Language Check */}
        <div
          className={`sketch-box-alt p-4 space-y-2 ${
            !plainLanguagePassed ? "border-[var(--oil-ochre-border)]" : ""
          }`}
        >
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-medium text-[var(--ink-secondary)]">
              Plain Language Check
            </span>
            {plainLanguagePassed ? (
              <span className="pigment-tag text-sm bg-[var(--oil-viridian-wash)] text-[var(--oil-viridian)]">
                <CheckCircle2 className="w-3 h-3" />
                <span>Passed</span>
              </span>
            ) : (
              <span className="pigment-tag text-sm bg-[var(--oil-ochre-wash)] text-[var(--oil-ochre)]">
                <AlertCircle className="w-3 h-3" />
                <span>Jargon Crutch</span>
              </span>
            )}
          </div>
          <p className="font-serif text-xs sm:text-sm text-[var(--ink-primary)] leading-relaxed">
            {plainLanguagePassed
              ? "Explained mechanisms in everyday terms."
              : `Unexplained terms: ${unresolvedJargon.join(", ")}`}
          </p>
        </div>

        {/* Gate 3: Stress-Test Check */}
        <div
          className={`sketch-box p-4 space-y-2 ${
            !stressTestPassed ? "border-[var(--oil-ochre-border)]" : ""
          }`}
        >
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-medium text-[var(--ink-secondary)]">
              Stress-Test Check
            </span>
            {stressTestPassed ? (
              <span className="pigment-tag text-sm bg-[var(--oil-viridian-wash)] text-[var(--oil-viridian)]">
                <CheckCircle2 className="w-3 h-3" />
                <span>Defended</span>
              </span>
            ) : (
              <span className="pigment-tag text-sm bg-[var(--oil-ochre-wash)] text-[var(--oil-ochre)]">
                <AlertCircle className="w-3 h-3" />
                <span>Unverified</span>
              </span>
            )}
          </div>
          <p className="font-serif text-xs sm:text-sm text-[var(--ink-primary)] leading-relaxed">
            {stressTestPassed
              ? "Coherently defended edge-case or cross-concept probe."
              : "Counterfactual boundary case was not yet defended."}
          </p>
        </div>
      </section>

      {/* 3. Judge Mentor Synthesis */}
      <section className="sketch-box-alt p-6 space-y-2.5">
        <div className="flex items-center gap-2">
          <Scale className="w-4 h-4 text-[var(--oil-primary)]" />
          <h3 className="font-serif text-sm font-semibold uppercase tracking-wide text-[var(--ink-secondary)] leading-none">
            Judge Mentor Synthesis
          </h3>
        </div>
        <p className="font-serif text-base sm:text-lg text-[var(--ink-primary)] leading-relaxed">
          {evaluation.debrief_summary}
        </p>
      </section>

      {/* 4. Mechanism Breakdown */}
      {pillarVerdicts.length > 0 && (
        <section className="sketch-box p-6 space-y-4" aria-label="Mechanism Breakdown">
          <div className="flex items-center justify-between gap-3 border-b border-dashed border-[var(--border-hairline)] pb-3">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-[var(--oil-viridian)]" />
              <h3 className="font-serif text-sm font-semibold uppercase tracking-wide text-[var(--ink-secondary)] leading-none">
                Mechanism Breakdown
              </h3>
            </div>
            <span className="text-xs text-[var(--ink-muted)] font-mono">
              {solidCount} / {totalPillars}
            </span>
          </div>

          <div className="divide-y divide-dashed divide-[var(--border-hairline)]">
            {pillarVerdicts.map((v) => {
              const badgeStyle =
                v.status === "solid" || v.status === "previously_verified"
                  ? "bg-[var(--oil-viridian-wash)] text-[var(--oil-viridian)]"
                  : v.status === "shaky"
                    ? "bg-[var(--oil-ochre-wash)] text-[var(--oil-ochre)]"
                    : "bg-[var(--oil-sienna-wash)] text-[var(--oil-sienna)]";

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
                      <span className="text-xs font-mono text-[var(--ink-muted)] shrink-0">
                        {v.pillar_index + 1}.
                      </span>
                      <h4 className="font-display text-base font-semibold text-[var(--ink-primary)]">
                        {v.pillar_name}
                      </h4>
                    </div>
                    <span className={`pigment-tag text-sm shrink-0 ${badgeStyle}`}>
                      {statusLabel}
                    </span>
                  </div>

                  {v.evidence_quote && (
                    <blockquote className="pl-3 border-l-2 border-[var(--oil-viridian)] font-serif text-sm text-[var(--ink-secondary)] italic">
                      &ldquo;{v.evidence_quote}&rdquo;
                    </blockquote>
                  )}

                  {v.gap_note && (
                    <p className="font-serif text-xs sm:text-sm text-[var(--ink-secondary)] leading-relaxed">
                      {v.gap_note}
                    </p>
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
          <button type="button" onClick={onViewInGraph} className="btn-brush">
            <Network className="w-4 h-4" />
            <span>View in Knowledge Graph</span>
          </button>
        )}
        {onViewTranscript && (
          <button type="button" onClick={onViewTranscript} className="btn-ink">
            <MessageSquare className="w-4 h-4" />
            <span>View Socratic Dialogue</span>
          </button>
        )}
        {!isGroundedOrSynthesized && onReReadSource && (
          <button
            type="button"
            onClick={() => onReReadSource(evaluation.source_id)}
            className="btn-ink"
          >
            <BookOpen className="w-4 h-4" />
            <span>Re-read Source &amp; Continue</span>
          </button>
        )}
        <button type="button" onClick={onRetry} className="btn-ink">
          <RotateCcw className="w-4 h-4" />
          <span>
            {!isGroundedOrSynthesized && totalPillars > 0
              ? "Reinforce Remaining Gaps"
              : "Reinforce Concept"}
          </span>
        </button>
        <button type="button" onClick={onBackToFeed} className="btn-ink">
          <span>Back to Feed</span>
        </button>
      </footer>
    </motion.div>
  );
}
