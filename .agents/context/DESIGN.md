# Visual System & Design Standards: Cognitive Studio

**Product:** Kvasa (`kvasa`) — Open-Source Learn-by-Teaching AI Platform  
**Design System Name:** Cognitive Studio  
**Target Environment:** React 19 + Vite + TypeScript + Tailwind CSS + shadcn/ui + Lucide React  
**Status:** Approved Project Visual Specification  

---

## 1. Visual Direction: Cognitive Studio

The **Cognitive Studio** aesthetic reflects deep intellectual inquiry, epistemic rigor, and focused mental clarity. It rejects generic "AI SaaS" templates (excessive purple gradients, floating glass bubbles, and cartoonish 3D mascots) in favor of an **editorial, purposeful workspace**:
- A **dark obsidian-slate canvas (`#0B0F17`)** for the Knowledge Graph and studio workspace, giving physical weight and spatial depth to conceptual nodes.
- A **high-contrast editorial Reader surface** designed for long-form, uninterrupted intellectual reading with generous line heights and balanced typography.
- Precise, **semantic node mastery tokens** that communicate cognitive state instantly and accessibly across all views.
- Clean, refined **Lucide React icons** throughout with an uncompromising **zero-emoji** rule.

---

## 2. Color Palette & Semantic Design Tokens

### 2.1 Canvas & Workspace Neutrals
| Token Name | Hex Code | HSL / RGB | Usage |
|---|---|---|---|
| `canvas-base` | `#0B0F17` | `rgb(11, 15, 23)` | Knowledge Graph background, application shell, navigation frame |
| `surface-panel` | `#111827` | `rgb(17, 24, 39)` | Cards, sidebar containers, session dialogue panels |
| `surface-elevated` | `#1F2937` | `rgb(31, 41, 55)` | Dropdowns, modals, floating toolbars, active hover states |
| `surface-border` | `#374151` | `rgb(55, 65, 81)` | Card borders, divider lines, grid coordinates |
| `surface-border-subtle` | `#1F2937` | `rgb(31, 41, 55)` | Graph canvas grid dots, subtle separators |
| `text-primary` | `#F9FAFB` | `rgb(249, 250, 251)` | Primary headings, active user messages, titles |
| `text-secondary` | `#D1D5DB` | `rgb(209, 213, 219)` | Body copy, student responses, reader text in dark mode |
| `text-muted` | `#9CA3AF` | `rgb(156, 163, 175)` | Metadata, timestamps, placeholder text, inactive tabs |

### 2.2 Semantic Node Mastery Tokens
Node mastery status is strictly signaled using dedicated, high-contrast semantic tokens:

| Mastery State | Color Name | Hex Token | Glow / Tint Token | Border Token | Meaning & Usage |
|---|---|---|---|---|---|
| **Mastered** | Emerald | `#10B981` | `rgba(16, 185, 129, 0.15)` | `#059669` | Session score >= 70; concept thoroughly understood and linked with semantic edges |
| **Partial** | Amber | `#F59E0B` | `rgba(245, 158, 11, 0.15)` | `#D97706` | Incomplete explanation or session score < 70; causal gaps identified |
| **Jargon / Misconception** | Coral | `#F43F5E` | `rgba(244, 63, 94, 0.15)` | `#E11D48` | Unexplained technical terms, invalid causal leaps, or cognitive misconceptions |

### 2.3 Brand & Action Accents
| Token Name | Hex Code | Usage |
|---|---|---|
| `accent-primary` | `#3B82F6` | Primary action buttons ("Start Teaching", "Evaluate Session"), active focus rings |
| `accent-primary-hover` | `#2563EB` | Hover state for primary buttons |
| `accent-voice-active` | `#EF4444` | Recording pulse ring when microphone is active |

### 2.4 Editorial Reader Surface
The Reader provides a dedicated high-legibility surface:
- **Dark Editorial (Default):** Background `#0E131F`, text `#E2E8F0`, headers `#FFFFFF`, max reading width `68ch`.
- **Light Editorial (Toggle):** Background `#FBFBFA` (warm parchment), text `#1A202C`, headers `#0F172A`, borders `#E2E8F0`.

---

## 3. Absolute Iconography & Typography Rules

### 3.1 Strict Iconography Rule
- **Lucide Icons Only:** All UI icons, navigation buttons, action triggers, status chips, and graph node markers must use icons from `lucide-react`.
- **Zero Emojis:** Do **not** use emojis anywhere in UI controls, navigation items, status badges, buttons, empty states, or metric displays. Emojis trivialize the visual hierarchy and degrade accessibility.

#### Recommended Lucide Icon Mappings:
| Concept / Action | Lucide Icon |
|---|---|
| Curated Feed / Reader | `BookOpen` / `Library` |
| Ingest Source | `Import` / `Link2` |
| Teaching Studio | `Sparkles` / `MessageSquare` |
| Voice Microphone (Idle) | `Mic` |
| Voice Microphone (Recording) | `MicOff` / `Radio` |
| Knowledge Graph | `Network` / `Share2` |
| Student AI Avatar | `GraduationCap` / `User` |
| Judge Agent / Evaluation | `Scale` / `Award` |
| Mastered Status | `CheckCircle2` |
| Partial Status | `Clock` |
| Jargon / Misconception | `AlertCircle` / `HelpCircle` |
| Experience Points (XP) | `Zap` |
| Student Level | `TrendingUp` |
| Graph Edge Connection | `ArrowRight` / `GitCommit` |

### 3.2 Typography Scale & Families
- **Editorial Headings:** `font-serif` (`Newsreader`, `Charter`, or high-grade serif) or clean geometric sans (`Inter`, `font-semibold` / `font-bold`).
- **Body & Dialogue Copy:** `Inter`, `-apple-system`, `BlinkMacSystemFont`, `sans-serif`.
  - Reader line height: `leading-relaxed` (1.75).
  - Reader paragraph max-width: `max-w-prose` (approx 65ch to 70ch).
- **Technical & Jargon Tokens:** `JetBrains Mono`, `ui-monospace`, `monospace` (`text-xs font-mono`) for flagged jargon chips, embeddings, and score tables.

---

## 4. Key Surfaces & Layout Patterns

### 4.1 The Knowledge Graph Canvas
- **Background:** Solid obsidian-slate (`#0B0F17`) overlaid with subtle coordinate dots (`#1F2937` at 24px spacing).
- **Nodes:**
  - Radial circular nodes (36px to 54px diameter depending on importance).
  - Center label in `text-xs font-medium` (`#F9FAFB`).
  - Colored halo matching status:
    - Mastered: `#10B981` ring with soft emerald shadow.
    - Partial: `#F59E0B` ring with soft amber shadow.
    - Misconception: `#F43F5E` ring with soft coral shadow.
  - Hover: Node elevates with a subtle pulse; adjacent edges brighten.
- **Edges:**
  - Directed curved cubic bezier or smooth lines (`#374151`, width 1.5px).
  - Mastered connections have a subtle gradient flow.
  - Clicking an edge opens the **Relationship Inspector Card** showing the semantic explanation of how the two concepts link.
- **HUD (Heads-Up Display):**
  - Top-left: Filter bar (All, Mastered, Partial, Misconception) and domain selector.
  - Top-right: Student Level & XP pill (`Zap` icon, `#F59E0B` text).
  - Bottom-right: Zoom / pan / reset canvas controls.

### 4.2 The Editorial Reader View
- **Layout:** Centered single-column layout (`max-w-3xl mx-auto px-6 py-12`).
- **Header:**
  - Domain category pill (e.g., `TECH`, `PHILOSOPHY` in `text-xs uppercase font-mono tracking-wider text-muted`).
  - Article Title (`text-3xl sm:text-4xl font-serif font-bold text-primary tracking-tight`).
  - Meta row: Estimated read time, source domain, publication date.
- **Floating Action Bar (Sticky Bottom):**
  - "Teach this Concept" button (`accent-primary`, prominent with `Sparkles` or `BookOpen` icon).
  - Audio listen toggle or font-size adjustment.

### 4.3 The Teaching Studio (Dialogue Interface)
- **Layout:** Two-column split on desktop (Left: Source summary & Concept outline; Right: Interactive dialogue) or focused distraction-free conversation view.
- **Student AI Turn:**
  - Left-aligned bubble in `surface-panel` (`#111827`) with subtle border (`#1F2937`).
  - Small `GraduationCap` badge labeled "Student".
  - Naive, curious phrasing.
- **User Turn:**
  - Right-aligned bubble in `accent-primary/10` with blue border (`#3B82F6/40`).
- **Flagged Jargon Chip:**
  - When the Student AI flags unexplained terminology, a compact Coral chip (`#F43F5E/20` background, `#F43F5E` text and border) appears inline or below the student prompt: `[Flagged Jargon: "quaternion"]`.
- **Input Bar:**
  - Text input expanding up to 4 lines with clean border.
  - Push-to-talk or tap-to-record microphone button (`Mic` icon) with red pulse animation while listening.
  - Send button (`ArrowUp` or `CornerDownLeft`).
  - Top-right persistent header action: "Evaluate Session" (`Scale` icon).

### 4.4 The Judge Evaluation Scorecard
- **Presentation:** High-impact modal or slide-over sheet (`surface-panel` with `#374151` border).
- **Mastery Banner:**
  - Overall score >= 70: Emerald badge with `CheckCircle2` icon: **"Mastery Achieved! Added to Knowledge Graph"**.
  - Overall score < 70: Amber badge with `AlertCircle` icon: **"Needs Refinement"**.
- **Score Matrix:**
  - 4 circular or linear progress gauges:
    - Accuracy (`0-100%`)
    - Clarity (`0-100%`)
    - Simplicity (`0-100%`)
    - Completeness (`0-100%`)
- **Qualitative Breakdown:**
  - Two distinct comparison lists:
    - **Covered Points:** Green checkmark (`CheckCircle2`), plain English description.
    - **Missed Opportunities:** Coral cross (`XCircle`), highlights causal claims that were skipped.
  - Feedback summary paragraph written in clear, constructive language.
- **Action Buttons:** "View in Knowledge Graph" (Emerald button) or "Retry Teaching".

---

## 5. Interaction States & Transitions

### 5.1 Hover & Focus States
- Buttons transition background and transform slightly (`transition-all duration-150 ease-out active:scale-[0.98]`).
- Focus rings use `ring-2 ring-accent-primary ring-offset-2 ring-offset-canvas-base`.

### 5.2 Voice Recording State
- Microphone button pulses smoothly (`animate-pulse`) with a glowing crimson ring (`ring-4 ring-red-500/30`).
- Audio waveform visualizer or timer indicator ("00:14 - Listening...") gives immediate continuous feedback.

### 5.3 Knowledge Graph Drag & Zoom
- Graph canvas supports smooth inertia panning and pinch-to-zoom.
- Dragging a node calculates spring positions with velocity decay.
- Double-clicking a node centers the camera on the concept cluster.

---

## 6. Accessibility & Responsive Targets

- **Target Standard:** WCAG 2.2 AA.
- **Color Contrast:**
  - Primary text (`#F9FAFB`) on obsidian canvas (`#0B0F17`): **16.8:1** (Far exceeds 4.5:1 requirement).
  - Emerald badge (`#10B981`) on dark panel (`#111827`): **5.2:1**.
  - Coral warning (`#F43F5E`) on dark panel: **4.8:1**.
- **Keyboard Navigation:**
  - Full tab-index traversal across feed articles, input controls, dialogue history, and graph node selection.
  - `Escape` key closes sheets, modals, and inspectors.
- **Mobile Responsive Viewports:**
  - 390px × 844px (Mobile): Bottom-sheet for node inspector, full-screen conversation with sticky bottom voice/text bar.
  - 768px × 1024px (Tablet): Collapsible sidebar with toggleable graph view.
  - 1440px × 900px (Desktop): Full dual-pane studio layout and multi-column feed grid.

