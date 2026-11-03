# Design Standards

**Status:** Authoritative design and frontend quality standards  
**Frontend:** React + Vite + TypeScript + Tailwind CSS  
**UI foundations:** shadcn/ui  
**Design quality:** Impeccable  
**Icons:** Lucide React  
**Purpose:** Establish visual consistency, prevent generic AI-generated interfaces, and ensure every feature follows an intentional, maintainable design system.

> This document defines design principles and implementation rules. It does not prescribe one universal visual identity for all projects. Each application must establish its own visual direction based on its PRD, users, product purpose and brand requirements.

## 1. Design Philosophy

The interface must be designed around the product, its users and the tasks they need to complete.

A visually attractive interface that is confusing, inconsistent or difficult to use is not a good design.

Prioritize:

1. Clear visual hierarchy.
2. Distinct and intentional art direction.
3. Strong usability and predictable interactions.
4. Consistency across pages and components.
5. Accessibility and responsive behavior.
6. Performance and maintainability.
7. Meaningful motion and visual details.

Avoid defaulting to familiar AI-generated design patterns simply because they are easy to produce.

Every significant visual decision should have a reason.

## 2. Project-Specific Visual Identity

Every new project must establish its own visual direction before substantial UI implementation begins.

The visual identity must be informed by:

- The project's PRD.
- Target audience and user expectations.
- Product category and purpose.
- Brand requirements, if any.
- Reference products or visual inspiration, when provided.
- Functional and accessibility requirements.

### 2.1 Design Direction

Before building the first substantial interface:

1. Read the project PRD and relevant product context.
2. Understand the primary users and the tasks they perform.
3. Identify any visual references or brand constraints supplied by the user.
4. Explore and propose a coherent visual direction.
5. Establish the primary typography, color palette, spacing system, surface treatments, component styles and interaction principles.
6. Review and approve the direction before implementing the rest of the application.

Do not choose a generic design direction without understanding the product.

When important design decisions are unresolved, identify them explicitly rather than silently inventing a brand identity.

### 2.2 Record the Visual System

Once the direction is established, document it in the project-specific `.agents/context/DESIGN.md`. This `docs/DESIGN.md` file is reusable starter guidance and must remain project-agnostic.

The project-specific design system must define:

- Color palette and semantic color tokens.
- Typography families, weights and type scale.
- Spacing scale.
- Container and layout conventions.
- Border and radius scale.
- Shadows and elevation, when used.
- Component variants.
- Iconography rules.
- Interaction and motion conventions.
- Responsive layout behavior.

Keep these decisions centralized in reusable design tokens and component styles.

Do not scatter arbitrary color values, font declarations, radii and spacing decisions across individual components.

### 2.3 No Universal Theme

The starter does not mandate:

- A specific font family.
- A fixed primary color.
- Light mode or dark mode.
- Glassmorphism, minimalism, brutalism or any other aesthetic.
- A particular landing-page layout.

These are project-specific design decisions.

The chosen visual direction must be distinctive, coherent and suitable for the product.

## 3. Impeccable — Mandatory Design Skill

**Impeccable is the primary design workflow and quality tool for frontend development.**

It must be used for new interface design, focused improvements, design critique and visual quality checks.

Official repository: https://github.com/pbakaus/impeccable

Official documentation: https://impeccable.style/docs/

### 3.1 Installation and Initialization

Install Impeccable in the coding-agent environment using its official installation instructions.

Typical installation:

```bash
npx impeccable install
```

After installation, reload the coding environment and initialize the project:

```text
/impeccable init
```

Impeccable should understand:

- Product purpose.
- Target audience.
- User goals.
- Supported platform.
- Relevant brand commitments.
- Design constraints.

Review and correct the generated product context.

### 3.2 Design Before Implementation

For a genuinely new application or major visual redesign:

- Establish the product context first.
- Use Impeccable to explore and resolve the visual direction before building the full interface.
- Use a design brief or shape workflow when the design needs deliberate planning.
- Review the selected direction before expanding it across the application.
- Record the approved visual system in `.agents/context/DESIGN.md`, not in this reusable starter standards file.

Do not interpret this as requiring a separate design exercise before every small component or feature.

For an existing application, preserve the established visual system unless a redesign is explicitly requested.

### 3.3 Incremental Feature Development

When implementing an additional feature in an existing product:

1. Inspect the existing application and its design system.
2. Inspect the closest existing pages and components.
3. Identify the relevant layout, component variants and design tokens.
4. Understand the existing interaction patterns.
5. Extend the established design system.
6. Use Impeccable to critique and polish the new work.

Do not independently select a new visual direction for every page.

A normal feature request is not permission to redesign the entire application.

### 3.4 Impeccable Workflows

Use the appropriate workflow for the actual task:

| Task | Impeccable workflow |
|---|---|
| New interface direction | `/impeccable` or a focused design brief |
| Existing design review | `/impeccable critique` |
| Visual refinement | `/impeccable polish` |
| Accessibility and implementation review | `/impeccable audit` |
| Reduce unnecessary visual complexity | `/impeccable distill` |
| Improve layout hierarchy | `/impeccable layout` |
| Improve typography | `/impeccable typeset` |
| Adapt existing interface to another viewport | `/impeccable adapt` |
| Record an established visual system | `/impeccable document` |

These tools assist design judgment; their output must still be reviewed.

A critique is a review, not permission to automatically apply every proposed change.

### 3.5 Automatic Design Checks

Configure Impeccable's automatic design checks when supported by the coding environment.

For Google Antigravity:

- Verify that the installed skill and hook configuration are recognized.
- Run the official diagnostic workflow when setup is uncertain.
- Enable automatic checks where supported.
- Confirm that the detector actually runs during UI editing.
- Do not assume installation automatically means hooks are active.

Where automatic hooks are unavailable or unreliable, manual detector scans are mandatory.

Typical commands:

```bash
# Scan source files
npx impeccable detect frontend/src/

# Scan the running desktop interface
npx impeccable detect http://localhost:5173

# Scan at a mobile viewport
npx impeccable detect --viewport 390x844 http://localhost:5173
```

Use the actual frontend development URL when it differs from the example.

### 3.6 Design Context Files

Impeccable maintains product and design context separately.

For projects using this documentation structure:

- `docs/PRD.md`: authoritative product requirements.
- `docs/DESIGN.md`: reusable starter design standards; do not overwrite them with project-specific tokens.
- `.agents/context/PRODUCT.md`: supplemental Impeccable product context derived from the PRD.
- `.agents/context/DESIGN.md`: the application's approved, project-specific visual system.
- `.impeccable/design.json`: generated design metadata; do not edit manually.
- `.impeccable/surfaces/`: optional page-specific design briefs.

The files under `.agents/context/` are project-specific context, not replacements for `docs/PRD.md` or `docs/DESIGN.md`. Run the Impeccable document workflow against `.agents/context/DESIGN.md`. Never point it at `docs/DESIGN.md`.

When the project changes:

- Update product context when users, goals or requirements change.
- Update `.agents/context/DESIGN.md` when the approved project visual system changes; update `docs/DESIGN.md` only when reusable starter standards themselves change.
- Revisit page-specific briefs when their purpose changes.
- Refresh generated design metadata using Impeccable's documented workflow.

Review generated documentation before accepting it. It must describe intentional design decisions, not accidental implementation patterns.

## 4. Anti-AI-Slop Standards

The interface must not look like a generic AI-generated template.

### 4.1 Absolute Iconography Rule

**Do not use emojis as application UI icons.**

This includes:

- Navigation icons.
- Action buttons.
- Feature icons.
- Status indicators.
- Badges.
- Sidebar items.
- Dashboard metric icons.
- Decorative interface elements.

Use Lucide React for standard interface icons.

Use purpose-designed SVG illustrations or appropriate assets when a custom visual is genuinely required.

Emojis may appear in user-generated content or product content when the product explicitly supports them, but they are not a substitute for interface iconography.

### 4.2 Avoid Generic AI Patterns

Do not introduce these patterns by default:

- Unnecessary purple or multicolor gradients.
- Excessive glow effects.
- Glassmorphism without a clear reason.
- Nested cards inside nested cards.
- Identical grids of cards on every page.
- Oversized decorative icon tiles.
- Arbitrary floating decorative shapes.
- Pulsing status dots without meaningful status behavior.
- Excessive pill-shaped containers.
- Large meaningless hero illustrations.
- Generic dashboard layouts unrelated to the product's workflows.
- Decorative grid backgrounds used without purpose.
- Excessively rounded controls on every interface element.
- Repeated gradient text headings.
- Unnecessary animations that distract from the task.

These are not universal bans on individual techniques. A gradient, card grid or blur effect may be appropriate when the design genuinely requires it.

The rule is to avoid using visual patterns as decoration without a product-specific reason.

### 4.3 No Fabricated Content

Never invent:

- User statistics.
- Performance metrics.
- Testimonials.
- Customer logos.
- Reviews and ratings.
- Activity histories.
- Business outcomes.
- Product capabilities.
- Integration availability.

Use truthful sample data for development and label it appropriately.

Never present hardcoded demonstration data as live or verified information.

### 4.4 Product-Specific Character

Every project should have an intentional visual identity rather than looking like a recolored copy of a popular dashboard template.

Consider:

- A typography system that fits the product.
- Meaningful information hierarchy.
- Purposeful use of whitespace and density.
- Distinctive but usable layouts.
- Contextual illustrations and visual assets.
- Clear differentiation between primary and secondary actions.

A distinct design does not require visual complexity. Restraint can be deliberate; generic styling is not.

## 5. Component Architecture and Reuse

The frontend uses a shared component system to maintain consistency.

### 5.1 Foundational Components

Use shadcn/ui as the default foundation for common UI primitives.

Examples:

- Button.
- Input.
- Textarea.
- Select.
- Checkbox.
- Radio group.
- Dialog.
- Sheet.
- Dropdown menu.
- Tooltip.
- Tabs.
- Table.
- Toast or notification primitives.

Components must be themed using the project's design tokens.

Treat shadcn/ui as source code that the project owns and can customize, not as an unchangeable external visual system.

### 5.2 Component Reuse

Before building a new component:

1. Search the existing project for an appropriate component.
2. Inspect whether it can support the required behavior through existing variants or composition.
3. Extend it when doing so preserves clarity and maintainability.
4. Create a separate component when the new behavior or visual responsibility is genuinely different.

Do not duplicate buttons, dialogs, form fields or other recurring primitives with slightly different styling.

Do not force unrelated feature components into one giant universal component.

### 5.3 Component Discovery Sources

Use high-quality component sources when they offer a better implementation than building a complex effect from scratch.

Potential sources include:

| Source | Intended use |
|---|---|
| shadcn/ui | Foundational UI primitives |
| 21st.dev | Component discovery and ready-to-integrate UI |
| React Bits | Creative interactions, effects and distinctive components |
| Magic UI | Animation-oriented interface components |
| Aceternity UI | Decorative and visually expressive components |
| Cult UI | Distinctive reusable components |
| Origin UI | Additional component implementations |
| Motion Primitives | Motion-oriented component patterns |
| Agent Elements | AI chat and agent interface components |

These are discovery sources, not mandatory dependencies.

### 5.4 Component Integration Rules

Before integrating an external component:

- Inspect the actual source code.
- Check its license and attribution requirements.
- Review its dependencies.
- Check whether it introduces unnecessary packages.
- Inspect accessibility and keyboard support.
- Check responsive behavior.
- Confirm compatibility with the project's React and TypeScript versions.
- Verify that it can be styled using existing design tokens.
- Test it in the actual application.

Prefer copying or adapting a small, understandable implementation when licensing permits and that is more maintainable than adding a large dependency.

Do not install an entire component library just to use one component.

Every integrated component must visually belong to the application's established design system.

## 6. Animation and Motion Standards

Motion must communicate meaningful behavior, provide feedback or improve the experience.

Do not animate elements merely because an animation is possible.

### 6.1 Animation Tool Selection

| Tool | Use |
|---|---|
| CSS transitions and animations | Simple hover, focus and state transitions |
| Motion (formerly Framer Motion) | Standard React transitions, gestures and interface interactions |
| GSAP | Complex timelines, scroll-driven storytelling and advanced landing-page animation |
| React Three Fiber + Three.js + Drei | Genuine custom 3D scenes |

Do not install all animation libraries by default.

Choose the smallest tool that handles the requirement reliably.

### 6.2 Existing Components First

For sophisticated effects, search existing high-quality components and implementations before attempting to construct complicated animation systems from scratch.

Prefer verified, reusable effects over custom-generated 3D or shader implementations that the agent cannot reliably explain or maintain.

Use GSAP only when the interaction genuinely benefits from timeline-based control or advanced scroll-driven behavior.

Use `@gsap/react` and its React integration correctly so animations are cleaned up with component lifecycle.

### 6.3 Motion Rules

- Respect `prefers-reduced-motion`.
- Avoid unnecessary looping animations.
- Avoid excessive parallax and scroll-jacking.
- Do not animate large portions of the interface without a usability reason.
- Keep interaction feedback responsive.
- Avoid animations that block important user actions.
- Use consistent timing and easing conventions.
- Ensure animations remain usable on mobile and lower-powered devices.

## 7. Typography and Content Design

Typography must be part of the visual identity.

Define:

- Primary typeface.
- Secondary typeface, if needed.
- Monospace typeface, if needed.
- Font weights.
- Type scale.
- Line heights.
- Letter spacing.
- Text hierarchy.

### Rules

- Do not use a default typeface merely because it is common in AI-generated interfaces.
- Avoid using too many font families.
- Maintain readable line lengths.
- Use typography to establish hierarchy rather than relying only on font size and color.
- Avoid excessive uppercase labels.
- Avoid unnecessary bold text.
- Avoid long blocks of centered body copy.
- Do not use decorative typography where clarity is more important.

Interface copy must be direct and understandable.

Avoid meaningless labels, generic marketing statements and unnecessary explanatory text.

## 8. Responsive Design

Every interface must work across supported viewport sizes.

Responsive design must be considered during implementation, not added as a cleanup exercise.

### Required viewports

At minimum, inspect:

| Device category | Example viewport |
|---|---|
| Mobile | 390 × 844 |
| Tablet | 768 × 1024 |
| Desktop | 1440 × 900 |

These are verification examples, not the only supported screen sizes.

### Rules

- Use flexible layouts and CSS constraints.
- Avoid fixed widths that cause horizontal overflow.
- Ensure navigation adapts appropriately.
- Make tables usable on smaller screens.
- Ensure dialogs and sheets fit small viewports.
- Preserve information hierarchy on mobile.
- Do not simply shrink desktop layouts.
- Ensure touch interactions are comfortable.
- Avoid hover-only interactions.
- Use responsive typography where appropriate.
- Check long text, empty states and unusually large content.

Do not hide essential functionality merely to make a mobile screenshot look clean.

## 9. Accessibility Requirements

Accessibility must be included in normal frontend development.

Use WCAG 2.2 AA as the default accessibility target.

### Mandatory practices

- Use semantic HTML elements.
- Provide accessible names for controls.
- Associate form fields with labels.
- Use correct heading hierarchy.
- Support keyboard navigation.
- Provide visible focus indicators.
- Ensure dialogs manage focus correctly.
- Use appropriate ARIA attributes where native HTML is insufficient.
- Do not convey status through color alone.
- Provide useful alternative text for meaningful images.
- Maintain readable text contrast.
- Respect reduced-motion preferences.
- Ensure interactive elements have usable target sizes.
- Avoid inaccessible custom controls when native primitives are sufficient.

Use axe-core or an equivalent automated accessibility checker.

Automated checks do not replace keyboard and screen-reader verification where appropriate.

## 10. Interface States

Every data-driven interface must account for more than the ideal successful state.

Depending on the feature, design and implement:

- Loading state.
- Empty state.
- Error state.
- Success feedback.
- Disabled state.
- Partial data state.
- Permission-denied state.
- Offline or network failure state.
- Long-content state.

Examples:

- A table should not appear blank while data is loading.
- An empty dashboard should explain what the user can do next.
- Failed actions should provide actionable feedback.
- Disabled controls should communicate why they are unavailable where appropriate.
- Destructive operations should require appropriate confirmation.

Do not use skeleton loaders everywhere. Use loading indicators that reflect the actual interaction and expected wait.

## 11. Design Tokens and Styling

Use centralized design tokens.

With Tailwind CSS, map the project's design tokens into reusable theme variables and component styles.

Centralize:

- Color tokens.
- Typography tokens.
- Spacing conventions.
- Radius scale.
- Shadow or elevation scale.
- Border colors.
- Focus styles.
- Interaction states.
- Z-index conventions where required.

### Rules

- Prefer semantic tokens such as `primary`, `surface`, `muted`, `border` and `destructive` over arbitrary color literals.
- Avoid introducing a new color for a single component without reviewing the design system.
- Avoid arbitrary one-off spacing and radius values.
- Do not duplicate token definitions in multiple files.
- Do not use `!important` as a routine styling strategy.
- Avoid deeply nested conditional class strings that are difficult to understand.
- Keep component variants explicit and consistent.
- Use the existing Tailwind conventions of the project rather than introducing a second styling system.

Any deliberate addition to the design system must be documented.

## 12. Page and Layout Consistency

The application should have reusable layout patterns.

Examples include:

- Application shell.
- Main navigation.
- Sidebar.
- Page header.
- Content container.
- Forms.
- Tables.
- Detail views.
- Drawers and dialogs.

These are patterns to establish where appropriate, not a requirement to create every component before a project needs it.

### Incremental Development Rule

When adding a page:

1. Inspect the existing application shell.
2. Inspect pages that perform similar tasks.
3. Reuse established page layouts.
4. Reuse typography and spacing conventions.
5. Preserve navigation behavior.
6. Maintain consistent loading, empty and error states.
7. Extend components only when necessary.

Do not introduce a second navigation system, page header style or button system without an explicit design decision.

## 13. Asset and Illustration Standards

Use assets that are appropriate for the product and have clear usage rights.

Preferred sources:

- Original project assets.
- Properly licensed illustrations.
- Verified component-library assets.
- Product-specific SVG illustrations.
- Appropriate icon libraries.
- Verified photography or 3D assets when the product needs them.

Rules:

- Verify licenses and attribution requirements.
- Do not use random images merely to fill whitespace.
- Avoid unrelated stock photography.
- Do not generate placeholder logos and present them as real brands.
- Optimize images for their intended dimensions and delivery format.
- Prefer SVG for simple scalable interface illustrations.
- Use meaningful alt text.
- Avoid oversized decorative assets that reduce performance.

Third-party asset provenance and license details must be recorded in `ASSETS_ATTRIBUTION.md` when applicable.

## 14. Performance and Implementation Quality

Visual quality must not come at the cost of an unnecessarily heavy application.

Rules:

- Avoid unnecessary dependencies.
- Lazy-load expensive components where appropriate.
- Use code splitting for substantial routes or features.
- Optimize images and media.
- Avoid unnecessary animation work.
- Avoid excessive component re-rendering.
- Keep large data tables and charts performant.
- Use virtualization when actual collection sizes justify it.
- Avoid loading expensive 3D experiences before they are needed.
- Maintain a reasonable JavaScript bundle size.

Do not introduce advanced performance abstractions without measurement or a specific requirement.

## 15. Design Verification Workflow

Every meaningful frontend change must be reviewed in the rendered browser interface.

A successful TypeScript check or production build does not prove that the UI is visually correct.

### Required workflow

1. Read the relevant PRD and design context.
2. Inspect the existing application and related components.
3. Implement the feature using established patterns.
4. Start the application.
5. Open the actual rendered page in the browser.
6. Inspect desktop and mobile layouts.
7. Test interactions and state transitions.
8. Run relevant Impeccable critique or audit workflows.
9. Run the Impeccable detector against changed UI source and rendered pages.
10. Fix genuine findings and document intentional exceptions.
11. Capture or inspect screenshots as verification evidence.

Use Playwright for browser automation and repeatable visual and functional verification.

### Impeccable Detector

At minimum, run:

```bash
npx impeccable detect frontend/src/
npx impeccable detect http://localhost:5173
npx impeccable detect --viewport 390x844 http://localhost:5173
```

Use the actual Vite port and appropriate application routes.

The detector can identify common design issues, including contrast problems, overflow, AI design patterns and drift from documented fonts, colors, radii and type sizes.

Treat its findings as review input, not unquestionable design decisions.

Fix genuine defects. Intentional exceptions must be narrow, documented and explainable.

### Browser Verification

Use Playwright to verify:

- Navigation.
- Form interactions.
- Dialogs and dropdowns.
- Responsive behavior.
- Loading and error states.
- Keyboard interaction.
- Important user journeys.
- Visual regressions where screenshot comparison is configured.

Do not claim visual verification was completed when the application was never opened in a browser.

## 16. Design Change Policy

Changes to the approved design system must be deliberate.

Before introducing a new:

- Font family.
- Primary color.
- Radius scale.
- Navigation pattern.
- Button variant.
- Animation system.
- Component library.
- Layout convention.

Check whether an existing design decision already covers the requirement.

If the design system genuinely cannot express the required direction, propose the smallest justified change.

Significant changes must be recorded in `DECISIONS.md`.

A full redesign requires explicit user approval. Ordinary feature development must preserve the established visual identity.

## 17. Taste Skill and Other Design Skills

Impeccable is the primary ongoing design and quality workflow.

A separate art-direction skill, such as a design-taste or frontend design skill, may optionally be used during initial visual exploration when it offers a distinct benefit.

However:

- Do not automatically run competing design skills for every feature.
- Do not let multiple skills invent conflicting design systems.
- Do not apply a greenfield art-direction workflow to ordinary feature additions.
- Do not let a generated design direction override an approved `DESIGN.md`.
- Use one approved design system as the source of truth.

## 18. Definition of Done — Frontend

A frontend task is not complete until all applicable checks pass:

- [ ] Requirements match the PRD.
- [ ] Existing design conventions are preserved.
- [ ] Reusable components are used appropriately.
- [ ] No prohibited emoji-based interface icons are introduced.
- [ ] No fabricated data or unsupported product claims are introduced.
- [ ] Responsive layouts are checked.
- [ ] Loading, empty, error and success states are handled where applicable.
- [ ] Keyboard and accessibility requirements are addressed.
- [ ] Actual browser behavior is verified.
- [ ] Impeccable checks have been run.
- [ ] Genuine design issues have been resolved.
- [ ] Relevant tests pass.
- [ ] Documentation is updated when design decisions change.

A task may have intentional exceptions, but they must be explicit and justified rather than silently ignored.

## 19. Official References

- [Impeccable — Official Documentation](https://impeccable.style/docs/)
- [Impeccable — Context Files](https://impeccable.style/docs/context/)
- [Impeccable — Improve an Existing Design](https://impeccable.style/docs/improve-design/)
- [Impeccable — Detector](https://impeccable.style/docs/detector/)
- [shadcn/ui](https://ui.shadcn.com/)
- [Tailwind CSS](https://tailwindcss.com/docs)
- [Lucide](https://lucide.dev/guide/packages/lucide-react)
- [Motion](https://motion.dev/)
- [GSAP](https://gsap.com/docs/)
- [React Bits](https://reactbits.dev/)
- [21st.dev](https://21st.dev/)
- [Playwright](https://playwright.dev/)
- [WCAG 2.2](https://www.w3.org/TR/WCAG22/)