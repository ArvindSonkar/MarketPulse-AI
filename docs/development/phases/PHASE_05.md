# Phase 05: Prediction engine

## Objective

Produce versioned calibrated forecasts with explicit horizons and leak-free feature snapshots.

## Entry and exit gates

All tasks are NOT_STARTED. Start only in an authorized session after verifying listed dependencies. Follow [AGENTS.md](../../../AGENTS.md), update [state](../DEVELOPMENT_STATE.md) before implementation and stop after one bounded task. Exit requires every task below to be COMPLETED with actual validation evidence; entering the next phase requires authorization.

## Validation convention

Commands run from the repository root. These are **future acceptance targets**: referenced application files, scripts and tests do not exist at bootstrap. Implement the named checks as part of each task, resolve supported tool versions, and record actual commands/results in SESSION_LOG.md. Use a disposable local test database for integration tests; never production data. Tests use synthetic fixtures/mocked providers, require no paid calls and must exercise the acceptance criteria. If a command changes, update this contract and explain why. Run `python scripts/validate_workflow.py` after documentation updates as well.

## P5-T01 — Prediction targets and point-in-time features

- Description: Prediction targets and point-in-time features.
- Dependencies: P4-T04
- Implementation scope: Define supported horizons/return classes and build immutable market/news/event features with availability timestamps and version hashes.
- Expected deliverables: Target specification, feature builder and leakage tests.
- Acceptance criteria: Future or revised-late input cannot enter a historical feature set; exchange sessions govern horizons; missing data is represented explicitly.
- Validation commands:

```powershell
python -m pytest backend/tests/prediction/test_features.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P5-T02 — Baseline, training splits and model candidates

- Description: Baseline, training splits and model candidates.
- Dependencies: P5-T01
- Implementation scope: Implement reproducible baseline, XGBoost and LightGBM training with scikit-learn preprocessing and chronological purged splits.
- Expected deliverables: Training pipeline, versioned dataset manifests and synthetic training tests.
- Acceptance criteria: No overlapping target leakage across splits; preprocessing fits only training data; seeds/configs/manifests are recorded; candidate metrics compare with baseline.
- Validation commands:

```powershell
python -m pytest backend/tests/prediction/test_training.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P5-T03 — Calibration and probability contract

- Description: Calibration and probability contract.
- Dependencies: P5-T02
- Implementation scope: Fit calibration on separate validation windows; report Brier/log loss, calibration and coverage by horizon with held-out evaluation.
- Expected deliverables: Calibration code, probability schema and metric tests.
- Acceptance criteria: Probabilities are finite, bounded and sum correctly; calibration does not fit on final holdout; unsupported/low-data cases are explicit.
- Validation commands:

```powershell
python -m pytest backend/tests/prediction/test_calibration.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P5-T04 — Prediction persistence and read API

- Description: Prediction persistence and read API.
- Dependencies: P5-T03
- Implementation scope: Serve model-versioned predictions with feature/provider provenance and explanations; retain original predictions immutably.
- Expected deliverables: Prediction service, persistence/API routes and integration tests.
- Acceptance criteria: Repeated requests have documented idempotence; model/universe/horizon/as-of data are stored; explanations do not invent confidence; unavailable models fail clearly.
- Validation commands:

```powershell
python -m pytest backend/tests/integration/test_prediction_api.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.
