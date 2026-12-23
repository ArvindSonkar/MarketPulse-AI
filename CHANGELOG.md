# Changelog

Only record actual repository changes. Planned functionality belongs in ROADMAP.md and phase documents.

## P2-T04 - Optional paid adapters (2026-12-23)

- Added offline-tested Responses analysis and Groww CASH quotes, adapter-owned capability/run/expiry gates and single-use concrete HTTP dispatch authority. No order/account/fund routes, hidden retries, model substitution or paid fallback.
- Reused atomic process-local ledger/factory/contracts; added versioned exact micro-INR bounds and explicit provider usage estimates. Unknown usage/ambiguous failures retain the full reservation; no invoice accuracy claim.
- Added 57 synthetic acceptance tests; final backend 221 PASS/one live skip, frontend 29 PASS, lint/format/types/build and repository/CI checks PASS. Existing dependencies and locks unchanged.
- Dated official policy, architecture, troubleshooting and resumable records synchronized. Reviewed OpenAI snapshot deprecated; Groww entitlement/licensing/scope unresolved. All live bindings disabled. Durable shared budgets, crash recovery and billing reconciliation remain prerequisites.
- Phase 02 COMPLETED (4/4 offline). P3-T01 NOT_STARTED. No provider calls, expenditure, model downloads, infrastructure changes, commit or push.

## Unreleased - 2026-12-22

- Completed P1-T04 on Rancher Desktop Moby: digest-pinned PostgreSQL 18.7/pgvector 1.0.0, Redis 8.12.2 and MLflow 3.18.2 with persistent volumes, authenticated health checks, local credentials, telemetry off and resource limits.
- Corrected the prepared internal-only development network to a project bridge with explicit/default loopback publication; verified active bindings and Windows/Rancher-WSL access. Disposable test networks remain internal and portless.
- Added standard-library setup/check scripts and 15 offline safety tests; verified exact SQL/Redis/MLflow metadata/artifact persistence after restart and container recreation with scoped cleanup. Adjusted bounded MLflow acceptance timeout after a recorded post-restart failure.
- Recovered interruption without reimplementing, re-pulling images or deleting development volumes. Three development services healthy; no disposable test resources remain. Phase 01 is 4/6 complete; P1-T05 remains NOT_STARTED.
- Application source/lockfiles unchanged; relevant backend/frontend regressions and repository validators pass. No providers, models, ingestion, predictions, trading, commit or push.

## Unreleased - 2026-12-21

- Completed recovered P1-T03: responsive Next.js/React dashboard shell, reusable components and strict TypeScript; all research features explicitly unavailable with no fabricated market data.
- Added a typed same-origin server-mediated health/readiness boundary with timeouts, bounded responses, redaction, loading/error/retry states and no browser secrets.
- Pinned Node 24.24.0/npm 11.21.3 and frontend dependencies with package-lock.json; local runtime reused without replacing global tools.
- Added 29 contract tests, seven browser scenarios and a real FastAPI connectivity/security smoke script; production build, lint, strict types and repository checks pass. No infrastructure/provider work, commit or push.
- Phase 01 is 3/6 complete; P1-T04 is next. See SESSION_LOG.md and HANDOVER.md for evidence and platform limits.

## Unreleased — 2026-12-18

- Added minimal FastAPI application factory, typed safe configuration, liveness and bounded readiness responses [P1-T02].
- Added an isolated CPython 3.13.18 backend environment, uv 0.14.0 metadata and uv.lock; no global Python replacement.
- Added 33 offline tests, Ruff lint/format and strict mypy configuration. Verified real loopback startup, missing required checks and redacted startup failures; all smoke servers stopped.
- Recovered partially implemented P1-T02 after interruption, preserving existing source and correcting formatting/deprecated test-client dependency.
- Added repository scaffold READMEs for frontend, backend, infrastructure and CI [P1-T01].
- Added sourced foundation decisions, Node 24/CPython 3.13 selectors and toolchain.json; selected npm 11/uv with Linux workers and documented Windows setup. No runtimes or dependencies were installed in P1-T01.
- Added a dependency-free foundation validator with optional scaffold-only scope enforcement; verified nine negative cases and later-source compatibility.
- Added persistent agent instructions, interruption recovery and task-boundary rules.
- Added project vision, 12 development phase specifications, task tracking, state, session log, handover and known issues.
- Added safe configuration placeholders and Git exclusions for secrets and generated/private artifacts.
- Added a dependency-free documentation validator.
- No market-intelligence features implemented; Phase 01 has the scaffold and minimal backend only. See [session log](docs/development/SESSION_LOG.md) for actual evidence and limitations.

## P1-T05 - Offline CI

Added pinned least-permission CI, locked setup, shared portable quality runner and policy regression probes. Local checks pass; hosted execution pending. No application or infrastructure behavior changes.

## P1-T06

Added opt-in authenticated PostgreSQL/pgvector and Redis readiness, locked drivers, fresh configuration/outage/recovery integration tests and local development runbook. Phase 01 local closure verified. Recorded hosted P1-T05 CI success.

## P2-T01

Added typed provider protocols, immutable provenance/availability envelopes, capability registry, redacted error mapping and 23 synthetic contract tests. No concrete adapters or network calls.

## P2-T02 - 2026-12-23

Added typed provider selectors, fail-closed settings, injected four-protocol factory, scoped/expiring run approvals, exact atomic budget reservations and conservative settlement. Reuses P2-T01 registry/envelopes/errors and rejects future knowledge timestamps. Redacted exception contexts and added 58 synthetic gate tests. Free defaults and disabled paid flags preserved; no concrete adapters, dependencies, calls, models or infrastructure changes. Phase 02 2/4 complete; P2-T03 not started.

## P2-T03 - 2026-12-23

Added offline-tested free market, GDELT, RSS/Atom and local Ollama adapters; bounded injected HTTP transport with URL/DNS/redirect/stream safeguards, retry/quota controls and safe diagnostics. Added optional normalized metadata and 49 synthetic acceptance cases. Moved existing locked httpx2 to runtime dependencies without version changes. Established permanent ENGINEERING_STANDARDS.md and AGENTS requirement, dated provider policy and troubleshooting design. Live integrations remain disabled and unverified; no paid calls/models/infrastructure changes. Phase 02 3/4 complete; P2-T04 not started.
