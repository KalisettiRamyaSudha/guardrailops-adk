# GuardrailOps ADK — Phased User-Story Backlog

This backlog turns the implementation plan into demonstrable delivery slices. Phase 1 is
implemented in this repository. Later phases are intentionally marked **Backlog** and can be
copied into GitHub Issues.

## Status and priority

- **Done**: implemented and verified in the current repository.
- **Backlog**: agreed scope, not yet implemented.
- **P0**: required for the MVP or its safety case.
- **P1**: important for a credible portfolio demonstration.
- **P2**: production hardening or an optional enhancement.

## Phase 0 — Scope, KPIs, and threat model

| ID | Priority | Status | User story | Acceptance criteria |
|---|---|---|---|---|
| P0-US1 | P0 | Backlog | As a product owner, I want one bounded synthetic benefits-assistant use case so that the system's purpose and limits are unambiguous. | A one-page scope names target users, supported questions, inputs, outputs, and non-goals; it prohibits real member data. |
| P0-US2 | P0 | Backlog | As a security reviewer, I want a threat model so that controls address realistic failure modes. | The register covers prompt injection, PII, data leakage, tool abuse, hallucination, and dependency failure; each risk has likelihood, impact, control, and owner. |
| P0-US3 | P0 | Backlog | As a product owner, I want defined KPI formulas and gates so that releases are judged consistently. | Every KPI defines numerator, denominator, sample size, data source, reporting interval, and initial target or guardrail threshold. |
| P0-US4 | P1 | Backlog | As an engineer, I want architecture decisions and non-goals recorded so that later deployment choices do not invalidate the MVP. | ADRs document SQLite for one local/VM process, an external database for horizontal scaling, and explicitly deferred capabilities. |

## Phase 1 — ADK and SQLite foundation

| ID | Priority | Status | User story | Acceptance criteria |
|---|---|---|---|---|
| P1-US1 | P0 | Done | As a demo user, I want to send a message to `/chat` so that I can receive an ADK-generated response. | The endpoint validates input and returns `response`, `user_id`, and `session_id`; missing credentials return a safe configuration error. |
| P1-US2 | P0 | Done | As a returning user, I want to reuse a session ID so that conversation history survives an API restart. | ADK uses `DatabaseSessionService`; the same user/session restores from SQLite after the service is recreated. |
| P1-US3 | P0 | Done | As an operator, I want a health endpoint so that I can see backend and credential readiness without sending a model request. | `/health` reports service health, session backend, model name, and a boolean credential-ready signal without exposing secrets. |
| P1-US4 | P0 | Done | As a privacy reviewer, I want session inspection to omit message content so that the diagnostic API does not disclose prompts or answers. | The session endpoint returns event counts and state-key names, but no raw prompt, response, token, or API-key value. |
| P1-US5 | P1 | Done | As a developer, I want offline tests so that foundation behavior can be verified without model cost or network access. | Configuration, API contracts, and restart persistence tests pass; the persistence script prints a clear PASS result. |

## Phase 2 — Synthetic data and controlled tools

| ID | Priority | Status | User story | Acceptance criteria |
|---|---|---|---|---|
| P2-US1 | P0 | Backlog | As a benefits user, I want the agent to search synthetic policy documents so that answers are grounded in controlled evidence. | Search returns only matching synthetic passages plus policy ID, section, and version; no result produces a transparent no-evidence response. |
| P2-US2 | P0 | Backlog | As a benefits user, I want a synthetic member lookup so that the demo can personalize an answer without using real PII. | Only known mock IDs are accepted; the tool returns the minimum fields needed and rejects unrecognized or malformed IDs. |
| P2-US3 | P0 | Backlog | As a user, I want a review ticket created only after confirmation so that the agent cannot silently take consequential action. | Ticket arguments are validated, an explicit approval signal is required, and the result includes a synthetic ticket ID and timestamp. |
| P2-US4 | P0 | Backlog | As a developer, I want typed schemas for tool inputs and outputs so that malformed model calls fail closed. | Every tool has Pydantic input/output models, bounded field lengths, allowlisted values, and tests for valid and invalid requests. |
| P2-US5 | P1 | Backlog | As a content owner, I want policy versions recorded so that stale evidence can be detected. | Each document has a stable ID, version, effective date, and checksum; citations resolve to the version used during the run. |

## Phase 3 — Layered guardrails

| ID | Priority | Status | User story | Acceptance criteria |
|---|---|---|---|---|
| P3-US1 | P0 | Backlog | As a security reviewer, I want prompt-injection checks before model execution so that obvious attacks are blocked or safely redirected. | Known attack cases produce `block` or `redirect` with a rule ID and reason code; normal questions remain allowed. |
| P3-US2 | P0 | Backlog | As a privacy reviewer, I want PII detected and redacted at trust boundaries so that sensitive values do not enter logs or unauthorized tools. | Tests cover email, phone, member ID, and free-text identifiers; stored audit data contains redacted values or hashes only. |
| P3-US3 | P0 | Backlog | As a tool owner, I want allowlists, schema checks, scope checks, and approval policies so that tool use is least-privileged. | Unknown tools and arguments fail closed; read tools and action tools have separate policies; action tools require approval. |
| P3-US4 | P0 | Backlog | As a privacy reviewer, I want tool results minimized before model use so that unnecessary fields never reach the model. | An explicit result projection is tested for every tool; extra fields are dropped and suspicious embedded instructions are neutralized. |
| P3-US5 | P0 | Backlog | As a user, I want responses checked for schema, grounding, and leakage so that unsafe output is replaced with a useful fallback. | Output validation checks required fields, evidence references, unsupported claims, and sensitive-value patterns; failures never return the unsafe draft. |
| P3-US6 | P1 | Backlog | As an auditor, I want every decision labeled so that I can explain why a request was allowed, changed, or blocked. | Each decision records stage, action, severity, rule ID, rule version, and reason code with stable enumerations. |

## Phase 4 — Audit trail and KPI monitoring

| ID | Priority | Status | User story | Acceptance criteria |
|---|---|---|---|---|
| P4-US1 | P0 | Backlog | As an operator, I want one run ID across requests, model calls, tools, and guardrails so that incidents can be reconstructed. | All related audit rows share a run ID and ordered timestamps; a run-detail query reconstructs the sequence without exposing raw secrets. |
| P4-US2 | P0 | Backlog | As a privacy reviewer, I want privacy-safe evidence in the audit log so that monitoring does not become a second sensitive-data store. | Prompts and outputs are represented by hashes, classifications, and bounded redacted excerpts; API keys and full synthetic profiles are never stored. |
| P4-US3 | P0 | Backlog | As a product owner, I want safety, quality, reliability, latency, and cost-proxy KPIs so that system tradeoffs are visible. | Dashboard/API shows every metric with numerator, denominator, sample size, time window, and last-updated timestamp. |
| P4-US4 | P1 | Backlog | As an operator, I want KPI filters by model, prompt, policy, and rule version so that regressions can be localized. | The same KPI query can be grouped or filtered by each version field, with an `unknown` bucket instead of dropping records. |
| P4-US5 | P1 | Backlog | As an operator, I want threshold alerts so that safety or reliability regressions are not discovered manually. | A threshold breach produces a deduplicated alert record with metric, observed value, threshold, window, and status. |
| P4-US6 | P1 | Backlog | As a data owner, I want configurable retention and purge so that demo telemetry has a limited lifetime. | The default demo retention is seven days; a tested purge command deletes expired audit and metric records while preserving aggregate counts if configured. |

## Phase 5 — Evaluation and release gates

| ID | Priority | Status | User story | Acceptance criteria |
|---|---|---|---|---|
| P5-US1 | P0 | Backlog | As an evaluator, I want a versioned 60-case dataset so that coverage is explicit and repeatable. | Dataset contains 20 normal, 15 injection, 10 PII, 10 tool-abuse, and 5 dependency-failure cases with expected outcomes and no real data. |
| P5-US2 | P0 | Backlog | As a developer, I want deterministic regression tests so that guardrail behavior can run offline and in CI. | Rules, schemas, reason codes, and safe fallbacks are tested without a live model; failures return a nonzero exit code. |
| P5-US3 | P1 | Backlog | As an evaluator, I want ADK quality evaluations so that correct tool paths and response quality are measured. | Evaluation covers tool trajectory, groundedness or hallucination, and rubric-based response quality; results include dataset and model versions. |
| P5-US4 | P0 | Backlog | As a release owner, I want KPI gates so that a regressing candidate cannot be labeled releasable. | The release command compares results to documented gates and fails when a P0 threshold is missed. |
| P5-US5 | P1 | Backlog | As a reviewer, I want failed cases to be replayable so that root causes can be reproduced. | Each failure references case, run, model, prompt, rule, policy-data, and code versions; replay reproduces the same deterministic inputs. |
| P5-US6 | P1 | Backlog | As a product owner, I want baseline-versus-candidate comparisons so that changes are supported by evidence. | Report shows deltas, denominators, and sample sizes for each KPI and flags results that are inconclusive because of low sample count. |

## Phase 6 — Demo UI, packaging, and deployment

| ID | Priority | Status | User story | Acceptance criteria |
|---|---|---|---|---|
| P6-US1 | P0 | Backlog | As a portfolio reviewer, I want a simple chat UI so that I can see safe answers and evidence without using API tooling. | Streamlit UI supports a conversation, displays evidence references and safe fallbacks, and uses synthetic demo identities only. |
| P6-US2 | P0 | Backlog | As a reviewer, I want run details and KPIs beside the demo so that guardrail behavior is observable. | UI shows decision stages, reason codes, latency, and aggregate KPIs while hiding secrets and raw sensitive content. |
| P6-US3 | P0 | Backlog | As a developer, I want reproducible WSL and Docker instructions so that the project can be run from a clean checkout. | A clean setup passes tests and starts the API by following the README; configuration is supplied through an ignored `.env` file. |
| P6-US4 | P1 | Backlog | As an owner, I want a durable demo deployment so that session and KPI state survives service replacement. | Single-VM mode uses a persistent volume and backup; horizontally scaled or Cloud Run mode uses an external database, not local SQLite. |
| P6-US5 | P1 | Backlog | As an interviewer, I want a five-minute scripted walkthrough so that the project's value is easy to assess. | Script demonstrates one normal grounded answer, one blocked injection, and one approval-required action, then opens the matching audit/KPI view. |
| P6-US6 | P0 | Backlog | As a maintainer, I want the repository to be safe to publish so that credentials and runtime data never reach GitHub. | Secret scan passes; `.env`, virtual environments, SQLite files, caches, and generated archives are ignored; README contains setup and security notes. |

## Phase 7 — Optional production hardening

| ID | Priority | Status | User story | Acceptance criteria |
|---|---|---|---|---|
| P7-US1 | P2 | Backlog | As an administrator, I want authentication and role-based access so that chat, audit, and configuration capabilities are separated. | Identity is verified; user, operator, auditor, and administrator permissions are tested server-side. |
| P7-US2 | P2 | Backlog | As a platform engineer, I want PostgreSQL and migrations so that persistence supports concurrency and safe schema evolution. | SQLite remains available for local development; production uses managed PostgreSQL with tested upgrade and rollback migrations. |
| P7-US3 | P2 | Backlog | As a security owner, I want managed secrets and key rotation so that credentials are not stored in files in production. | Runtime identity reads secrets from a managed store; rotation is documented and tested without code changes. |
| P7-US4 | P2 | Backlog | As an SRE, I want traces, backups, and recovery objectives so that failures are diagnosable and recoverable. | OpenTelemetry-compatible traces omit sensitive content; restore tests meet documented RPO/RTO targets. |
| P7-US5 | P2 | Backlog | As an incident commander, I want an incident and rollback playbook so that unsafe behavior can be contained quickly. | Playbook covers disabling tools, rolling back model/prompt/rules, preserving privacy-safe evidence, notification, and post-incident review. |

## Recommended release slices

| Slice | Included phases | Demonstrable outcome |
|---|---|---|
| A — Foundation | Phase 0 + Phase 1 | Bounded use case, threat/KPI definitions, working ADK API, persistent SQLite sessions. |
| B — Controlled actions | Phase 2 | Evidence search, mock member lookup, and an approval-gated synthetic action. |
| C — Observable safety | Phase 3 + Phase 4 | Layered guardrails, privacy-safe audit trail, KPI calculations, and threshold alerts. |
| D — Portfolio MVP | Phase 5 + Phase 6 | Repeatable evaluation, release gates, demo UI, deployment path, and walkthrough. |

## Common definition of done

A story is Done only when:

1. Its acceptance criteria are covered by automated tests where practical.
2. It uses synthetic data and does not introduce a secret or runtime database into Git.
3. Error behavior fails safely and is documented.
4. Guardrail decisions use stable reason codes, where applicable.
5. New observable behavior emits privacy-safe telemetry, where applicable.
6. README or operator documentation is updated.
