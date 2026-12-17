import { useRef, useState } from "react";
import * as Popover from "@radix-ui/react-popover";
import { motion } from "motion/react";
import { BookOpen, Clock, Feather, Library, LogOut, Network, User } from "lucide-react";

import type { VaultTelemetryResponse } from "../sessions/api/sessions-api";
import { PaletteToggle } from "../theme/palette-toggle";

export type WorkspaceTab = "curated" | "my-sources" | "knowledge-graph" | "session-history";

interface TopNavBarProps {
  activeTab: WorkspaceTab;
  inFocusedView?: boolean;
  onSelectTab: (tab: WorkspaceTab) => void;
  onBrandClick: () => void;
  onNavigateFormingGraph: () => void;
  userEmail?: string;
  telemetry?: VaultTelemetryResponse;
  onSignOut: () => Promise<void>;
}

const NAV_ITEMS: Array<{
  id: WorkspaceTab;
  label: string;
  icon: typeof BookOpen;
}> = [
  { id: "curated", label: "Feed", icon: BookOpen },
  { id: "my-sources", label: "Library", icon: Library },
  { id: "knowledge-graph", label: "Graph", icon: Network },
  { id: "session-history", label: "History", icon: Clock },
];

export function TopNavBar({
  activeTab,
  inFocusedView = false,
  onSelectTab,
  onBrandClick,
  onNavigateFormingGraph,
  userEmail,
  telemetry,
  onSignOut,
}: TopNavBarProps) {
  const [accountOpen, setAccountOpen] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const [signOutError, setSignOutError] = useState<string | null>(null);
  const popoverContentRef = useRef<HTMLDivElement>(null);

  const groundedTotal = (telemetry?.grounded_count ?? 0) + (telemetry?.synthesized_count ?? 0);

  const handleSignOut = async () => {
    setSigningOut(true);
    setSignOutError(null);
    try {
      await onSignOut();
      setAccountOpen(false);
    } catch (cause) {
      setSignOutError(cause instanceof Error ? cause.message : "Sign out failed.");
    } finally {
      setSigningOut(false);
    }
  };

  return (
    <>
      <header className="sticky top-0 z-40 h-[62px] bg-[var(--surface-card)] border-b-[1.5px] border-[var(--border-hairline)] px-4 sm:px-6 flex items-center">
        <div className="max-w-6xl w-full mx-auto flex items-center justify-between gap-2 sm:gap-4">
          {/* Left: Hand-inked Brand Button */}
          <button
            type="button"
            onClick={onBrandClick}
            className="flex items-center gap-2 sm:gap-2.5 group focus:outline-none rounded-xl pr-1 sm:pr-2 py-1 shrink-0"
            aria-label="Kvasa Home"
          >
            <span className="flex items-center justify-center w-9 h-9 bg-[var(--oil-primary-wash)] border-[1.5px] border-[var(--oil-primary-border)] text-[var(--oil-primary)] rounded-[12px_15px_13px_14px/14px_12px_15px_13px] transition-transform group-hover:-rotate-3">
              <Feather className="w-4 h-4" />
            </span>
            <span className="font-hand text-2xl sm:text-3xl font-bold tracking-tight text-[var(--ink-primary)] leading-none">
              Kvasa
            </span>
          </button>

          {/* Center (Desktop md+): 4 Primary Tabs */}
          <nav aria-label="Primary Navigation" className="hidden md:flex items-center gap-1.5">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = !inFocusedView && activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onSelectTab(item.id)}
                  aria-current={isActive ? "page" : undefined}
                  className={`relative flex items-center gap-2 px-3.5 py-2 font-serif text-[15px] leading-none rounded-xl transition-colors ${
                    isActive
                      ? "text-[var(--oil-primary)] font-semibold"
                      : "font-medium text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] hover:bg-[var(--surface-hover)]"
                  }`}
                >
                  <Icon className="w-4 h-4 shrink-0" />
                  <span>{item.label}</span>
                  {isActive && (
                    <motion.span
                      layoutId="active-nav-brush"
                      transition={{ type: "spring", stiffness: 440, damping: 34 }}
                      className="absolute left-2.5 right-2.5 -bottom-[3px] h-[5px] rounded-[40%_60%_35%_65%/70%_30%_70%_30%] -rotate-1 bg-[var(--oil-primary)]"
                    />
                  )}
                </button>
              );
            })}
          </nav>

          {/* Right: Universal Palette Toggle + User Account Popover */}
          <div className="flex items-center gap-2 sm:gap-2.5 shrink-0">
            <PaletteToggle />

            <Popover.Root open={accountOpen} onOpenChange={setAccountOpen}>
              <Popover.Trigger asChild>
                <button
                  type="button"
                  aria-label="Account menu"
                  className="w-9 h-9 flex items-center justify-center rounded-full border-[1.5px] border-[var(--border-hairline)] bg-[var(--surface-well)] hover:bg-[var(--surface-hover)] text-[var(--ink-primary)] transition-colors focus:outline-none focus:ring-2 focus:ring-[var(--oil-primary)]"
                >
                  <User className="w-4 h-4" />
                </button>
              </Popover.Trigger>

              <Popover.Portal>
                <Popover.Content
                  align="end"
                  sideOffset={10}
                  onOpenAutoFocus={(e) => {
                    e.preventDefault();
                    popoverContentRef.current?.focus();
                  }}
                  asChild
                  className="z-50 w-72 focus:outline-none"
                >
                  <motion.div
                    ref={popoverContentRef}
                    tabIndex={-1}
                    initial={{ opacity: 0, y: -6, scale: 0.97 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    transition={{ duration: 0.15, ease: "easeOut" }}
                    className="sketch-box p-4 space-y-3.5"
                  >
                    <div className="pb-2.5 border-b border-[var(--border-faint)]">
                      <span className="font-serif text-[11px] uppercase tracking-wider text-[var(--ink-muted)] block leading-none">
                        Studio Notebook
                      </span>
                      <p className="text-xs font-medium text-[var(--ink-primary)] truncate mt-1">
                        {userEmail ?? "Signed-in learner"}
                      </p>
                    </div>

                    {telemetry && (
                      <div
                        className="p-2.5 rounded-xl bg-[var(--surface-well)] border border-[var(--border-faint)]"
                        aria-label="Vault Telemetry"
                      >
                        <div className="flex flex-wrap items-center gap-1.5 text-xs">
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-[var(--oil-viridian-wash)] font-medium text-[var(--oil-viridian)] whitespace-nowrap">
                            <span className="font-mono">{groundedTotal}</span> Grounded
                          </span>
                          <button
                            type="button"
                            onClick={() => {
                              setAccountOpen(false);
                              onNavigateFormingGraph();
                            }}
                            className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-[var(--oil-ochre-wash)] font-medium text-[var(--oil-ochre)] hover:underline cursor-pointer whitespace-nowrap"
                          >
                            <span className="font-mono">{telemetry.forming_count}</span> Forming
                          </button>
                          {telemetry.misaligned_count > 0 && (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-[var(--oil-sienna-wash)] font-medium text-[var(--oil-sienna)] whitespace-nowrap">
                              <span className="font-mono">{telemetry.misaligned_count}</span>{" "}
                              Misaligned
                            </span>
                          )}
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-[var(--surface-card)] border border-[var(--border-faint)] font-medium text-[var(--ink-primary)] whitespace-nowrap">
                            <span className="font-mono">{telemetry.total_synapses}</span> Synapses
                          </span>
                        </div>
                      </div>
                    )}

                    {signOutError && (
                      <div
                        role="alert"
                        className="p-2 rounded-lg bg-[var(--oil-sienna-wash)] border border-[var(--oil-sienna-border)] text-[var(--oil-sienna)] text-xs"
                      >
                        {signOutError}
                      </div>
                    )}

                    <button
                      type="button"
                      disabled={signingOut}
                      onClick={() => void handleSignOut()}
                      className="w-full btn-ink flex items-center justify-center gap-2 px-3 py-2 text-xs font-medium"
                    >
                      <LogOut className="w-3.5 h-3.5" />
                      <span>{signingOut ? "Signing out..." : "Sign out"}</span>
                    </button>
                  </motion.div>
                </Popover.Content>
              </Popover.Portal>
            </Popover.Root>
          </div>
        </div>
      </header>

      {/* Mobile (< md) Fixed Bottom 4-Tab Bar */}
      <nav
        aria-label="Mobile Navigation"
        className="md:hidden fixed bottom-0 left-0 right-0 z-40 h-16 bg-[var(--surface-card)] border-t-[1.5px] border-[var(--border-hairline)] px-2 grid grid-cols-4 items-center"
      >
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = !inFocusedView && activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectTab(item.id)}
              aria-current={isActive ? "page" : undefined}
              className={`flex flex-col items-center justify-center gap-1 py-1.5 rounded-xl font-serif text-[12px] transition-colors ${
                isActive
                  ? "text-[var(--oil-primary)] font-semibold bg-[var(--oil-primary-wash)]"
                  : "font-medium text-[var(--ink-secondary)] hover:text-[var(--ink-primary)]"
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>
    </>
  );
}
