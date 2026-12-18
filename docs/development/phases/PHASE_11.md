# Phase 11: Automation and monitoring

## Objective

Run idempotent scheduled workflows with observable health, bounded retries and operational recovery.

## Entry and exit gates

All tasks are NOT_STARTED. Start only in an authorized session after verifying listed dependencies. Follow [AGENTS.md](../../../AGENTS.md), update [state](../DEVELOPMENT_STATE.md) before implementation and stop after one bounded task. Exit requires every task below to be COMPLETED with actual validation evidence; entering the next phase requires authorization.

## Validation convention

Commands run from the repository root. These are **future acceptance targets**: referenced application files, scripts and tests do not exist at bootstrap. Implement the named checks as part of each task, resolve supported tool versions, and record actual commands/results in SESSION_LOG.md. Use a disposable local test database for integration tests; never production data. Tests use synthetic fixtures/mocked providers, require no paid calls and must exercise the acceptance criteria. If a command changes, update this contract and explain why. Run `python scripts/validate_workflow.py` after documentation updates as well.

## P11-T01 — Scheduled pipeline orchestration

- Description: Scheduled pipeline orchestration.
- Dependencies: P10-T04
- Implementation scope: Wire Celery scheduling for ingestion, enrichment, prediction, evaluation and retraining with market calendars, locks and backpressure.
- Expected deliverables: Schedule configuration, task routing and scheduler tests.
- Acceptance criteria: Duplicate schedules cannot double-process; UTC/exchange holidays behave correctly; retraining never bypasses promotion; default paid scheduling is disabled.
- Validation commands:

```powershell
python -m pytest backend/tests/operations/test_scheduling.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P11-T02 — Metrics, structured logs and alert rules

- Description: Metrics, structured logs and alert rules.
- Dependencies: P11-T01
- Implementation scope: Instrument latency, freshness, queue backlog, failures, data/model drift and provider budget; redact secrets and avoid private payloads.
- Expected deliverables: Observability configuration, health endpoints and redaction tests.
- Acceptance criteria: Simulated failures generate useful telemetry; logs omit credentials/private records; stale feeds/models are visible; test alerts use a local sink.
- Validation commands:

```powershell
python -m pytest backend/tests/operations/test_observability.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P11-T03 — Failure recovery and replay operations

- Description: Failure recovery and replay operations.
- Dependencies: P11-T02
- Implementation scope: Add dead-letter/retry controls, worker restart recovery and outage handling; document bounded operator replay.
- Expected deliverables: Recovery commands, runbooks and failure-injection integration tests.
- Acceptance criteria: Worker crashes/provider outages do not lose or duplicate durable records; replay is bounded/auditable; exhausted retries remain visible.
- Validation commands:

```powershell
python -m pytest backend/tests/integration/test_pipeline_recovery.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P11-T04 — Operational dashboard and pipeline rehearsal

- Description: Operational dashboard and pipeline rehearsal.
- Dependencies: P11-T03
- Implementation scope: Expose service/job health and rehearse a full synthetic lifecycle from collection to outcome and eligible challenger without paid services.
- Expected deliverables: Operations UI, synthetic rehearsal command and integrated evidence.
- Acceptance criteria: An offline fixture completes the lifecycle; injected failures appear in UI; no automatic live execution or paid access occurs; operational limitations are documented.
- Validation commands:

```powershell
python -m pytest backend/tests/integration/test_pipeline_rehearsal.py
npm --prefix frontend run test -- operations
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.
