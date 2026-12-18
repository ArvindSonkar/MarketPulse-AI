# Phase 07: Continuous self-learning

## Objective

Govern supervised retraining, model comparison, promotion and rollback with reproducible evidence.

## Entry and exit gates

All tasks are NOT_STARTED. Start only in an authorized session after verifying listed dependencies. Follow [AGENTS.md](../../../AGENTS.md), update [state](../DEVELOPMENT_STATE.md) before implementation and stop after one bounded task. Exit requires every task below to be COMPLETED with actual validation evidence; entering the next phase requires authorization.

## Validation convention

Commands run from the repository root. These are **future acceptance targets**: referenced application files, scripts and tests do not exist at bootstrap. Implement the named checks as part of each task, resolve supported tool versions, and record actual commands/results in SESSION_LOG.md. Use a disposable local test database for integration tests; never production data. Tests use synthetic fixtures/mocked providers, require no paid calls and must exercise the acceptance criteria. If a command changes, update this contract and explain why. Run `python scripts/validate_workflow.py` after documentation updates as well.

## P7-T01 — Versioned training datasets and MLflow lineage

- Description: Versioned training datasets and MLflow lineage.
- Dependencies: P6-T04
- Implementation scope: Freeze verified matured labels/features; record dataset hashes, code/config versions, seeds and experiment artifacts in MLflow.
- Expected deliverables: Dataset builder, experiment metadata contract and lineage tests.
- Acceptance criteria: Only eligible labels enter training; repeated manifests identify identical snapshots; artifacts and private data stay outside Git; lineage is complete.
- Validation commands:

```powershell
python -m pytest backend/tests/learning/test_lineage.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P7-T02 — Retraining triggers and drift checks

- Description: Retraining triggers and drift checks.
- Dependencies: P7-T01
- Implementation scope: Schedule bounded supervised retraining based on sample growth/drift with locking and cooldown; skip insufficient data.
- Expected deliverables: Retraining orchestrator, drift report and scheduling tests.
- Acceptance criteria: Duplicate triggers cannot launch duplicate runs; immature/quarantined labels are excluded; data shortage is visible; training failure cannot replace champion.
- Validation commands:

```powershell
python -m pytest backend/tests/learning/test_retraining.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P7-T03 — Champion-challenger validation gates

- Description: Champion-challenger validation gates.
- Dependencies: P7-T02
- Implementation scope: Compare challengers to champion/baseline on frozen untouched chronological evaluation windows using predeclared thresholds and risk checks.
- Expected deliverables: Validation policy, comparison reports and promotion eligibility evaluator.
- Acceptance criteria: Rejected or inconclusive challengers stay unpromoted; calibration, sample coverage and regressions affect eligibility; holdout is not used for tuning.
- Validation commands:

```powershell
python -m pytest backend/tests/learning/test_challenger.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P7-T04 — Model registry, controlled promotion and rollback

- Description: Model registry, controlled promotion and rollback.
- Dependencies: P7-T03
- Implementation scope: Implement MLflow model version states, approved atomic promotion, compatibility checks and previous-champion rollback.
- Expected deliverables: Registry service, audit trail, rollback runbook and integration tests.
- Acceptance criteria: Only eligible approved versions promote; failed load preserves current champion; rollback restores prior compatible version and provenance; concurrent promotion is safe.
- Validation commands:

```powershell
python -m pytest backend/tests/integration/test_model_registry.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.
