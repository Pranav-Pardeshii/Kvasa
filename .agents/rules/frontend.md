---
trigger: model_decision
description: "Load for React pages/components, routing, frontend state and data fetching, forms, Supabase client usage, Tailwind styling, TypeScript or generated API types."
---

# Frontend Rules

Follow docs/ARCHITECTURE.md, docs/API.md and docs/DESIGN.md.

## Stack and structure

Use React, Vite, TypeScript strict mode, Tailwind CSS, React Router, TanStack Query, React Hook Form, Zod, shadcn/ui and Lucide React as the default stack. Keep features organized by business capability; avoid a giant global components directory.

Use pnpm for dependencies and scripts. Use Prettier for frontend formatting, ESLint for linting and TypeScript strict mode for type checking. Keep the lockfile synchronized. Do not add a library when an existing project dependency or a small, maintainable implementation is sufficient.

## API and state

- FastAPI OpenAPI is the contract source of truth. Generate API types with openapi-typescript and use openapi-fetch; never hand-edit generated files.
- Use TanStack Query for server state and cache lifecycle. Do not create duplicate ad hoc caches.
- Keep local UI state local; lift it only when shared behavior requires it.
- Validate forms with React Hook Form and Zod where appropriate.
- Handle loading, empty, error, success and disabled states explicitly.
- Do not treat hidden UI controls or client-side route guards as authorization.

The Supabase browser client manages the user session and obtains access tokens. Send the access token to FastAPI as a bearer token. Do not expose service-role keys or backend secrets in Vite variables or browser bundles.

## UI implementation

Read docs/DESIGN.md for reusable standards and .agents/context/DESIGN.md for the project's approved visual system when it exists. Inspect existing components before creating replacements. Use Lucide for interface icons; do not use emoji as UI icons.

Test keyboard behavior, focus, responsive layouts and meaningful interaction states. For nontrivial UI changes, run the app and inspect the actual browser output at the relevant desktop and mobile viewports. A successful build is not visual verification.

Do not install a complete component library to use one component without evaluating its code, license, accessibility, dependencies and bundle impact.
