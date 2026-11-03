# Product Requirements Document

> Starter template: replace this document with the requirements for the application created from this repository. Keep it as docs/PRD.md after cloning. Do not begin substantial implementation until the essential product intent, scope, permissions and acceptance criteria are clear.

## 1. Product summary

**Working name:**  
**One-sentence description:**  
**Product type/platform:**  
**Primary outcome for the user:**  

Explain what the product is, who it serves and what outcome it enables. Avoid implementation details unless they constrain the product.

## 2. Problem and evidence

**Problem being solved:**  
**Who experiences it:**  
**Current alternatives/workarounds:**  
**Evidence or source of the problem:**  

Separate observed facts from assumptions. Do not invent user research or market evidence.

## 3. Target users and roles

For each relevant user type, describe:
- Role/name.
- Goals and key tasks.
- Relevant technical/context constraints.
- Data they may access.
- Actions they may perform.

Do not create roles that have no meaningful permission or product distinction.

## 4. Goals and non-goals

### Product goals

List observable outcomes the product should achieve.

### Explicit non-goals

List capabilities or use cases that are intentionally excluded. Use this section to prevent scope creep.

## 5. Success metrics

Define a metric only when it is meaningful and can be measured.

| Metric | Definition/formula | Baseline | Target | Measurement method | Time window |
|---|---|---|---|---|---|
| Example: task completion rate | Completed target tasks / started target tasks | Unknown | To define | Product analytics | First 30 days |

Mark unknown baselines and targets as unknown rather than fabricating numbers. Distinguish product outcomes from vanity metrics.

## 6. User journeys

Describe the most important end-to-end workflows in order.

For each journey include:
1. Starting condition.
2. User action.
3. System response.
4. Relevant decision or failure branch.
5. Observable successful outcome.

Include alternative and error paths for workflows where failure materially affects the user.

## 7. Functional requirements

Assign each requirement a stable identifier. Requirements must describe observable behavior, not a proposed code structure.

Priority values:
- **Must:** required for the first usable release.
- **Should:** important, but a release can proceed without it.
- **Could:** useful improvement if capacity permits.
- **Won't (this release):** explicitly excluded from the current release.

| ID | Priority | Actor | Requirement / observable behavior | Preconditions and permission | Acceptance criteria |
|---|---|---|---|---|---|
| FR-001 | Must | Signed-in user | The user can create a project with a valid name. | User is authenticated. | AC-001 |

Use one requirement per row where possible. Avoid vague statements such as “the system should be user-friendly” or large requirements that hide several independent behaviors.

## 8. Acceptance criteria

Give every Must requirement testable acceptance criteria. Use Given/When/Then or explicit test steps.

**AC-001 — Create a project**
- Given an authenticated user with permission to create a project
- When they submit a valid project name
- Then the project is created and returned with its identifier and timestamps
- And the project is owned by the authenticated principal, not an owner ID supplied by the client

Include validation failures, unauthorized access, forbidden actions, conflicts and boundary cases where applicable. Acceptance criteria should be precise enough to become tests.

## 9. Domain entities and data ownership

Describe the conceptual entities needed by the product. This is not a physical database schema; implementation details belong in the database design.

| Entity | Purpose | Owner/tenant | Important attributes | Sensitive data / retention |
|---|---|---|---|---|
| Example: Project | Groups user work | User or organization | Name, status, created_at | No sensitive data |

Clarify:
- Which entity owns each record.
- Whether records are user-, organization- or globally owned.
- Which relationships are required.
- Whether soft deletion, retention or audit history is needed.
- Which fields are sensitive or must never be exposed to clients.

Do not define entities that have no supporting requirement.

## 10. Access and permission matrix

Use explicit rules for every protected resource. Replace the example roles with the actual roles required by the product.

| Role / principal | Resource | Read | Create | Update | Delete / administer | Conditions |
|---|---|---:|---:|---:|---:|---|
| Owner | Own project | Yes | Yes | Yes | Yes | Only records owned by caller |
| Other signed-in user | Another user's project | No | N/A | No | No | Unless explicitly shared |
| Anonymous | Private project | No | No | No | No | Public access must be specified separately |

Clarify organization/tenant membership, sharing, administrative exceptions and resource-concealment behavior. Never leave ownership implied.

## 11. States and transitions

Include this section only for entities or workflows with meaningful lifecycle states.

| Entity/workflow | Current state | Trigger / actor | Next state | Guard / side effect |
|---|---|---|---|---|
| Example: Project | Draft | Owner publishes | Active | Required fields must be valid |

List invalid transitions and whether transitions are reversible. If state changes have audit or notification requirements, state them.

## 12. Non-functional requirements

Specify measurable constraints only where they matter.

| Area | Requirement | Measurement / acceptance method |
|---|---|---|
| Performance | Example: p95 API latency under an agreed load | Load test with documented dataset and concurrency |
| Availability | Define only if the product has an availability target | Deployment/monitoring metric |
| Security | Protected resources require backend authorization | Automated cross-user tests |
| Accessibility | Target WCAG 2.2 AA for user-facing web UI | Automated checks plus manual keyboard review |
| Compatibility | List supported browsers/devices | Browser test matrix |
| Privacy / retention | Define data collection, retention and deletion rules | Data-flow and deletion tests |

Do not add arbitrary performance numbers without a realistic workload, or compliance claims that have not been validated.

## 13. Integrations and external dependencies

| Integration | Purpose | Data exchanged | Required or optional | Failure behavior |
|---|---|---|---|---|

Identify provider constraints, rate limits, credentials, callbacks/webhooks and fallback behavior. Never assume an integration exists merely because the starter supports it.

## 14. UX, content and design constraints

Record product-specific UX constraints, accessibility needs, supported viewports, brand requirements, visual references, terminology and content rules. The approved visual system is documented separately in .agents/context/DESIGN.md after design initialization.

## 15. Scope

### In scope for this release

List deliverables tied to functional requirement IDs.

### Out of scope

List excluded features, platforms, integrations and workflows.

## 16. Constraints and assumptions

Separate hard constraints from assumptions.

| Type | Statement | Impact if wrong | Validation / owner |
|---|---|---|---|
| Constraint | Example: must work on mobile web | High | Product owner |
| Assumption | Example: users have persistent internet access | Medium | Validate with users |

## 17. Risks and open questions

| ID | Question / risk | Why it matters | Blocks implementation? | Owner / next action |
|---|---|---|---|---|

Mark whether each unresolved item blocks the requested work. Do not disguise assumptions as approved decisions.

## 18. Release acceptance

The release is acceptable when:
- All Must requirements are implemented and their acceptance criteria pass.
- Ownership and authorization boundaries are verified.
- Critical user journeys work, including relevant failure paths.
- Required migrations and API contracts are verified.
- Applicable tests, type checks, lint and production builds pass.
- Known limitations and deferred Should/Could requirements are documented.

## 19. Optional feature specifications

A separate feature specification is not required for ordinary projects. For a large or complex project, create docs/specs/ only when a feature has enough independent behavior, state transitions, data rules or API contracts that the PRD would become unwieldy. Link each specification to its FR identifiers and keep the PRD as the product-level source of truth.
