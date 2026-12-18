# Phase 10: Free vs paid comparison

## Objective

Compare provider quality, coverage, latency and cost fairly while preserving explicit paid authorization.

## Entry and exit gates

All tasks are NOT_STARTED. Start only in an authorized session after verifying listed dependencies. Follow [AGENTS.md](../../../AGENTS.md), update [state](../DEVELOPMENT_STATE.md) before implementation and stop after one bounded task. Exit requires every task below to be COMPLETED with actual validation evidence; entering the next phase requires authorization.

## Validation convention

Commands run from the repository root. These are **future acceptance targets**: referenced application files, scripts and tests do not exist at bootstrap. Implement the named checks as part of each task, resolve supported tool versions, and record actual commands/results in SESSION_LOG.md. Use a disposable local test database for integration tests; never production data. Tests use synthetic fixtures/mocked providers, require no paid calls and must exercise the acceptance criteria. If a command changes, update this contract and explain why. Run `python scripts/validate_workflow.py` after documentation updates as well.

## P10-T01 — Controlled experiment specification

- Description: Controlled experiment specification.
- Dependencies: P9-T04
- Implementation scope: Define matched universes, windows, input snapshots, seeds, provider/model versions, cache policy and budgets; distinguish fixture from live evidence.
- Expected deliverables: Experiment schema, methodology document and validation tests.
- Acceptance criteria: Invalid unmatched comparisons are rejected; budget and approval fields are required for paid runs; fixture results cannot be labeled live evidence.
- Validation commands:

```powershell
python -m pytest backend/tests/experiments/test_specification.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P10-T02 — Isolated comparison runner and spend limits

- Description: Isolated comparison runner and spend limits.
- Dependencies: P10-T01
- Implementation scope: Run matched jobs through provider gates with reservation/accounting, timeouts, cancellation and resumable checkpoints; default to offline mocks.
- Expected deliverables: Experiment runner, spend accounting and budget tests.
- Acceptance criteria: Denied paid runs make zero calls; concurrent reservations cannot exceed cap; retries count costs conservatively; cancellation and partial failure preserve lineage.
- Validation commands:

```powershell
python -m pytest backend/tests/experiments/test_runner.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P10-T03 — Quality, latency, coverage and cost analysis

- Description: Quality, latency, coverage and cost analysis.
- Dependencies: P10-T02
- Implementation scope: Aggregate extraction/forecast metrics, missing coverage, latency distributions and costs with sample counts and uncertainty.
- Expected deliverables: Comparison analyzer, machine-readable report and analysis fixtures.
- Acceptance criteria: Known fixtures produce expected comparisons; unequal coverage and failure rates are reported; claims remain bounded by sample and test design.
- Validation commands:

```powershell
python -m pytest backend/tests/experiments/test_analysis.py
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.

## P10-T04 — Comparison report UI and experiment runbook

- Description: Comparison report UI and experiment runbook.
- Dependencies: P10-T03
- Implementation scope: Present comparisons and methodology with explicit provider/version/cost metadata; document an optional separately approved live experiment procedure.
- Expected deliverables: Dashboard comparison view, tests and docs/architecture/EXPERIMENTS.md.
- Acceptance criteria: UI distinguishes mocked/live and partial results; runbook includes approval/budget/stop conditions; default validation makes no paid calls.
- Validation commands:

```powershell
npm --prefix frontend run test -- provider-comparison
python -m pytest backend/tests/experiments
```

- Status: NOT_STARTED
- Known blockers: None recorded; prerequisites are represented by dependencies. Tool, license or service failures found during implementation must be recorded before proceeding.
