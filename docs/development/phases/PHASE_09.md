# Phase 09: Frontend dashboard

## Objective

Present transparent research workflows, provenance and service health through an accessible dashboard.

## Entry and exit gates

All tasks are NOT_STARTED. Start only in an authorized session after verifying listed dependencies. Follow [AGENTS.md](../../../AGENTS.md), update [state](../DEVELOPMENT_STATE.md) before implementation and stop after one bounded task. Exit requires every task below to be COMPLETED with actual validation evidence; entering the next phase requires authorization.

## Validation convention

Commands run from the repository root. These are **future acceptance targets**: referenced application files, scripts and tests do not exist at bootstrap. Implement the named checks as part of each task, resolve supported tool versions, and record actual commands/results in SESSION_LOG.md. Use a disposable local test database for integration tests; never production data. Tests use synthetic fixtures/mocked providers, require no paid calls and must exercise the acceptance criteria. If a command changes, update this contract and explain why. Run `python scripts/validate_workflow.py` after documentation updates as well.

## P9-T01 — Dashboard API integration and state handling

- Description: Dashboard API integration and state handling.
- Dependencies: P8-T04
- Implementation scope: Build typed read clients, navigation and loading/empty/error/stale states for actual backend contracts.
- Expected deliverables: Dashboard shell, client schemas and component tests.
- Acceptance criteria: Backend unavailable/empty/malformed states render clearly; no secret appears in browser configuration; keyboard navigation works.
- Validation commands:

```powershell
npm --prefix frontend run test -- dashboard-shell
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P9-T02 — News, stock and forecast views

- Description: News, stock and forecast views.
- Dependencies: P9-T01
- Implementation scope: Display universe search, mapped news, historical events and forecasts with probabilities, horizons, timestamps and model/provider provenance.
- Expected deliverables: Stock/news/forecast screens and view tests.
- Acceptance criteria: Data links retain provenance; stale predictions are marked; probabilities are not represented as guarantees; unknown/ambiguous mapping stays visible.
- Validation commands:

```powershell
npm --prefix frontend run test -- stock-forecast
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P9-T03 — Evaluation, model and research views

- Description: Evaluation, model and research views.
- Dependencies: P9-T02
- Implementation scope: Display matured outcomes, calibration, model versions, backtests and paper portfolios with assumptions and sample sizes.
- Expected deliverables: Evaluation/model/research screens and component tests.
- Acceptance criteria: Immature outcomes do not appear as wins/losses; model lineage is visible; paper views are labeled hypothetical and expose no real-money controls.
- Validation commands:

```powershell
npm --prefix frontend run test -- research-model
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P9-T04 — Dashboard accessibility and end-to-end checks

- Description: Dashboard accessibility and end-to-end checks.
- Dependencies: P9-T03
- Implementation scope: Exercise primary workflows using fixture-backed APIs; verify responsive layouts, accessible semantics and safe rendering of news text.
- Expected deliverables: Browser tests, accessibility evidence and dashboard runbook.
- Acceptance criteria: Core keyboard workflows pass; unsafe news markup cannot execute; loading/errors/mobile views are checked; production build passes.
- Validation commands:

```powershell
npm --prefix frontend run test:e2e
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.
