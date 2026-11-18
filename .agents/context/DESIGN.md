# Visual System & Design Standards: Cognitive Studio (Phase 4 Impeccable Overhaul)

**Product:** Kvasa (`kvasa`) — Open-Source Learn-by-Teaching AI Platform  
**Design System Name:** Cognitive Studio  
**Target Environment:** React 19 + Vite + TypeScript + Tailwind CSS + shadcn/ui + Lucide React  
**Status:** Approved Project Visual Specification (Phase 4 Distill Complete)  

---

## 1. Visual Direction: Cognitive Studio & Distill

The **Cognitive Studio** aesthetic reflects deep intellectual inquiry, epistemic rigor, and focused mental clarity. Phase 4 distilled away all "boxes inside boxes" clutter and developer debug tags, delivering a consumer-grade experience inspired by Duolingo Web, Readwise Reader, and Brilliant.org:
- A **crisp neutral zinc-obsidian canvas (`#09090B`)** with elevated surfaces (`#121215`, `#18181B`) and clean 1px borders (`#27272A`).
- A **clean Left-Rail Workspace Shell** on desktop with unified navigation, student XP/level telemetry, and zero duplicate workspace headers.
- A **distraction-free Lesson Mode** in `TeachingStudio`: full-viewport focus, zero telemetry sidebar boxes, an unboxed conversation stream directly on the obsidian canvas, and a single-border floating composer dock.
- Precise, **semantic node mastery tokens** (Emerald `#10B981`, Amber `#F59E0B`, Coral `#F43F5E`).
- Clean, refined **Lucide React icons** throughout with an uncompromising **zero-emoji** rule.

---

## 2. Color Palette & Semantic Design Tokens

### 2.1 Canvas & Workspace Neutrals
| Token Name | Hex Code | Usage |
|---|---|---|
| `canvas-base` | `#09090B` | Obsidian canvas background, full-screen lesson backdrop |
| `surface-panel` | `#121215` | Left sidebar rail, cards, modal dialogs, scorecard surfaces |
| `surface-elevated` | `#18181B` | Secondary cards, composer inner elements, active hover backgrounds |
| `surface-border` | `#27272A` | Crisp 1px borders, dividers, card boundaries |
| `surface-border-subtle` | `#18181B` | Canvas grid dots, subtle separators |
| `text-primary` | `#FAFAFA` | Primary headings, active user messages, titles |
| `text-secondary` | `#A1A1AA` | Body copy, secondary descriptions, metadata |
| `text-muted` | `#71717A` | Keyboard shortcuts, timestamps, inactive states |

### 2.2 Semantic Node Mastery Tokens
| Mastery State | Color Name | Hex Token | Glow / Tint Token | Border Token | Meaning & Usage |
|---|---|---|---|---|---|
| **Mastered** | Emerald | `#10B981` | `rgba(16, 185, 129, 0.15)` | `#059669` | Session score >= 70; concept thoroughly understood and linked with semantic edges |
| **Partial** | Amber | `#F59E0B` | `rgba(245, 158, 11, 0.15)` | `#D97706` | Incomplete explanation or session score < 70; causal gaps identified |
| **Jargon / Misconception** | Coral | `#F43F5E` | `rgba(244, 63, 94, 0.15)` | `#E11D48` | Unexplained technical terms, invalid causal leaps, or cognitive misconceptions |

### 2.3 Brand & Action Accents
| Token Name | Hex Code | Usage |
|---|---|---|
| `accent-primary` | `#10B981` | Primary action buttons ("Read & Teach", "Explain", "Evaluate Session"), brand badge |
| `accent-primary-hover` | `#059669` | Hover state for primary buttons |
| `accent-voice-active` | `#EF4444` | Recording pulse ring when microphone is active |

### 2.4 Editorial Reader Surface
- **Dark Editorial (Default):** Background `#09090B`, text `#E4E4E7`, headers `#FAFAFA`, borders `#27272A`, max reading width `max-w-3xl`.
- **Light Editorial (Toggle):** Background `#FBFBFA` (warm parchment), text `text-zinc-800` (`#27272A`), headers `text-zinc-900`, borders `border-zinc-200`.

---

## 3. Absolute Iconography & Typography Rules

### 3.1 Strict Iconography Rule
- **Lucide Icons Only:** All UI icons, navigation buttons, action triggers, status chips, and graph node markers must use icons from `lucide-react`.
- **Zero Emojis:** Do **not** use emojis anywhere in UI controls, navigation items, status badges, buttons, empty states, or metric displays.

### 3.2 Typography Scale & Families
- **UI & Headings:** `font-sans` (`Plus Jakarta Sans`, `Inter`, `sans-serif`). Never use `Newsreader` or `font-serif` for application UI, headings, buttons, or navigation controls; `font-serif` is strictly reserved for long-form article reading in `EditorialReader`.
- **Editorial Reader Body:** `font-serif` (`Newsreader`, `serif`) for long-form intellectual reading.
- **Numbers, Scores, XP & Timers:** `font-mono` (`JetBrains Mono`, `monospace`). Reserve `font-mono` strictly for numeric values, telemetry, timers, URLs, and code inputs; all UI form labels, buttons, and prose section headers must use `font-sans`.

---

## 4. Key Surfaces & Layout Patterns

### 4.1 Clean Left-Rail Workspace Shell (`sources-page.tsx`)
- When browsing (`Curated Feed`, `My Sources`, `Ingest Source`, `Knowledge Graph`, `Session History`), the layout is a 2-column shell:
  - **Left Rail (`w-64`):** Brand logo + title, 5 navigation items, Student Level & XP progress card, user email + sign out.
  - **Main Area (`max-w-5xl`):** Direct rendering of the active tab view with zero redundant top headers.
- When `activeSession` or `readingArticle` is active, the workspace switches to a **full-viewport focused view** (no left rail, no top workspace header).

### 4.2 Distraction-Free Lesson Mode (`teaching-studio.tsx`)
- **Top Lesson Bar:** Sticky `max-w-3xl` bar with Back button, article title, and Evaluate / Scorecard CTA.
- **Compact Progress Strip:** Horizontal 4-stage `StudentBrainMeter` (Confused Novice → Grasping Basics → Probing Mechanisms → Ready for Evaluation).
- **Unboxed Conversation:** `ChatDialogue` sits directly on the `#09090B` canvas without enclosing nested cards.
- **Single-Border Composer Dock:** `StudioInput` dock with transparent, borderless `textarea`, subtle keyboard hints, voice button, and vibrant Emerald Explain button.

### 4.3 Evaluation Scorecard (`evaluation-scorecard.tsx`)
- High-impact evaluation review with Mastery / Refinement banner, 4 circular metric gauges (Accuracy, Clarity, Simplicity, Completeness), Judge synthesis paragraph, Covered mechanisms list, and Missed opportunities list.

---

## 5. Accessibility & Responsive Targets

- **Target Standard:** WCAG 2.2 AA.
- **Color Contrast:**
  - Primary text (`#FAFAFA`) on obsidian canvas (`#09090B`): **18.9:1** (Far exceeds 4.5:1 requirement).
  - Emerald button (`#10B981`) with dark text (`#09090B`): **8.3:1**.
  - Coral callout (`#F43F5E`) on `#121215`: **4.8:1**.
- **Keyboard Navigation:** Full keyboard navigation support across tabs, input controls, and dialogue history.
