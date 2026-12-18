# Phase 06: Prediction outcome evaluation

## Objective

Create verifiable matured labels and reproducible model-performance reports.

## Entry and exit gates

All tasks are NOT_STARTED. Start only in an authorized session after verifying listed dependencies. Follow [AGENTS.md](../../../AGENTS.md), update [state](../DEVELOPMENT_STATE.md) before implementation and stop after one bounded task. Exit requires every task below to be COMPLETED with actual validation evidence; entering the next phase requires authorization.

## Validation convention

Commands run from the repository root. These are **future acceptance targets**: referenced application files, scripts and tests do not exist at bootstrap. Implement the named checks as part of each task, resolve supported tool versions, and record actual commands/results in SESSION_LOG.md. Use a disposable local test database for integration tests; never production data. Tests use synthetic fixtures/mocked providers, require no paid calls and must exercise the acceptance criteria. If a command changes, update this contract and explain why. Run `python scripts/validate_workflow.py` after documentation updates as well.

## P6-T01 — Outcome maturity and label rules

- Description: Outcome maturity and label rules.
- Dependencies: P5-T04
- Implementation scope: Define horizon completion, finality, adjusted returns, holidays, suspensions and missing outcomes without mutating predictions.
- Expected deliverables: Outcome specification, label calculator and maturity tests.
- Acceptance criteria: No outcome is labeled before maturity; corporate actions/calendar boundaries are covered; missing data produces pending/unavailable rather than fabricated labels.
- Validation commands:

```powershell
python -m pytest backend/tests/evaluation/test_labels.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P6-T02 — Idempotent evaluation worker

- Description: Idempotent evaluation worker.
- Dependencies: P6-T01
- Implementation scope: Select due predictions, calculate labels and persist versioned outcomes with correction and retry handling.
- Expected deliverables: Evaluation job, due-work query, outcome migration and integration tests.
- Acceptance criteria: Replays do not duplicate outcomes; parallel attempts are safe; corrected prices append auditable label revisions; crashes resume without losing work.
- Validation commands:

```powershell
python -m pytest backend/tests/integration/test_outcome_worker.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P6-T03 — Metrics and performance reporting

- Description: Metrics and performance reporting.
- Dependencies: P6-T02
- Implementation scope: Aggregate calibration, Brier/log loss, discrimination and coverage by model/horizon/sector/window with sample counts.
- Expected deliverables: Metrics service, report/read API and metric fixtures.
- Acceptance criteria: Known fixture scores are reproduced; missing and immature outcomes are excluded transparently; versions and sample sizes are included.
- Validation commands:

```powershell
python -m pytest backend/tests/evaluation/test_metrics.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P6-T04 — Label quality and evaluation replay

- Description: Label quality and evaluation replay.
- Dependencies: P6-T03
- Implementation scope: Add label completeness/quality gates and controlled replay/backfill for eligible historical windows.
- Expected deliverables: Quality checks, replay command and evaluation runbook.
- Acceptance criteria: Bad/missing labels are quarantined; replay preserves original forecast history and reports changes; identical snapshots reproduce evaluation metrics.
- Validation commands:

```powershell
python -m pytest backend/tests/evaluation/test_replay.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.
