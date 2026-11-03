---
trigger: model_decision
description: "Load for visual design, new pages, design-system changes, component styling, motion, responsive behavior, accessibility or Impeccable workflows."
---

# Design Rules

Follow docs/DESIGN.md for reusable standards. That file belongs to the starter's shared guidance and must not be overwritten with one application's visual tokens.

## Project-specific context

For each cloned application, maintain:
- .agents/context/PRODUCT.md: concise product context derived from docs/PRD.md.
- .agents/context/DESIGN.md: that application's approved visual direction, tokens, typography, component patterns and interaction rules.
- .impeccable/design.json and .impeccable/surfaces/: generated Impeccable metadata/optional page briefs, managed through its documented workflow.

Run Impeccable's document workflow against the project-specific design context, not docs/DESIGN.md. Review generated changes; do not blindly accept them.

## Workflow

1. Read the PRD, product context and current design context.
2. Inspect the current app shell, page, components and tokens.
3. Define or preserve a coherent product-specific visual identity.
4. Implement using reusable components and semantic tokens.
5. Run relevant Impeccable critique/audit and detector checks.
6. Verify actual browser rendering, interactions, responsive layouts and accessibility.

Impeccable is the primary ongoing design workflow. Verify skills and hooks are actually available. Do not assume installation makes automatic checks run. When automatic hooks are absent or unreliable, manual detector scans and Playwright/browser verification are required.

Do not introduce gradients, glows, glass effects, repeated card grids, oversized decorative icon tiles or animation without a clear product/design purpose. Do not fabricate metrics, testimonials or interface content. Prefer CSS for simple motion, Motion for ordinary React transitions and GSAP only when a sophisticated timeline is justified. Use Three.js/R3F only for genuine 3D requirements.

Target WCAG 2.2 AA. Verify keyboard interaction, visible focus, semantics, contrast, reduced motion, responsive behavior and loading/empty/error/success states.
