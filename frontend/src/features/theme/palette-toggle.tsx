import { motion } from "motion/react";
import { useTheme, type ThemeMode } from "./theme-provider";

const SWATCHES: Array<{
  mode: ThemeMode;
  label: string;
  dabStyle: React.CSSProperties;
}> = [
  {
    mode: "linen",
    label: "Linen",
    dabStyle: {
      background: "radial-gradient(circle at 35% 35%, #faf4e8 0%, #e4d2b2 100%)",
      borderColor: "rgba(91, 73, 57, 0.55)",
    },
  },
  {
    mode: "nocturne",
    label: "Nocturne",
    dabStyle: {
      background: "radial-gradient(circle at 35% 35%, #7a6248, #2a2119)",
      borderColor: "rgba(226, 206, 179, 0.45)",
    },
  },
];

export function PaletteToggle() {
  const { theme, setTheme } = useTheme();

  return (
    <div
      role="group"
      aria-label="Canvas theme"
      className="inline-flex items-center gap-0.5 p-1 rounded-[13px] border border-[var(--border-hairline)] bg-[var(--surface-well)]"
    >
      {SWATCHES.map((swatch) => {
        const isActive = theme === swatch.mode;
        return (
          <button
            key={swatch.mode}
            type="button"
            aria-pressed={isActive}
            onClick={() => setTheme(swatch.mode)}
            className={`relative inline-flex items-center gap-1.5 px-2.5 py-1 font-serif text-xs rounded-[10px] transition-all ${
              isActive
                ? "text-[var(--ink-primary)] font-semibold"
                : "text-[var(--ink-muted)] opacity-45 hover:opacity-85 hover:text-[var(--ink-primary)]"
            }`}
          >
            {isActive && (
              <motion.span
                layoutId="palette-active-pill"
                transition={{ type: "spring", stiffness: 420, damping: 34 }}
                className="absolute inset-0 rounded-[10px] bg-[var(--surface-hover)] border border-[var(--border-hairline)] shadow-xs"
              />
            )}
            <span
              aria-hidden="true"
              style={swatch.dabStyle}
              className="relative z-10 w-3 h-3 border rounded-[5px_7px_6px_6px/6px_5px_7px_6px] shrink-0"
            />
            <span className="relative z-10">{swatch.label}</span>
          </button>
        );
      })}
    </div>
  );
}
